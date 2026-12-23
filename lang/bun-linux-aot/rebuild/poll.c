/* FreeBSD amd64 probe of the Linux exercise image's seven-byte poll.
 * Check kernel signal delivery and resumption only, without a JSC VM. */
#include <sys/mman.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <ucontext.h>

extern void poll_once(void *);
extern const char poll_pc[], resume_pc[];
__asm__(".text\n"
        "poll_once:\n"
        "pushq %r13\n"
        "movq %rdi, %r13\n"
        "poll_pc:\n"
        "movl -1048576(%r13), %r11d\n"
        "resume_pc:\n"
        "popq %r13\n"
        "retq\n");

static volatile sig_atomic_t hits;
static char *page;

static void
fault(int sig, siginfo_t *info, void *context)
{
    mcontext_t *mc = &((ucontext_t *)context)->uc_mcontext;
    if (sig != SIGSEGV || info->si_addr != page ||
        (uintptr_t)mc->mc_rip != (uintptr_t)poll_pc ||
        (uintptr_t)mc->mc_r13 != (uintptr_t)(page + 1048576))
        _exit(2);
    mc->mc_rip = (uintptr_t)resume_pc;
    ++hits;
}

int
main(void)
{
    struct sigaction sa = { .sa_sigaction = fault, .sa_flags = SA_SIGINFO };
    sigemptyset(&sa.sa_mask);
    if ((uintptr_t)resume_pc - (uintptr_t)poll_pc != 7 ||
        sigaction(SIGSEGV, &sa, NULL) != 0)
        return 1;
    page = mmap(NULL, 1048576 + getpagesize(), PROT_READ | PROT_WRITE,
        MAP_PRIVATE | MAP_ANON, -1, 0);
    if (page == MAP_FAILED)
        return 1;
    for (int i = 0; i < 1000; ++i) {
        poll_once(page + 1048576);
        if (hits != i || mprotect(page, getpagesize(), PROT_NONE))
            return 1;
        poll_once(page + 1048576);
        if (hits != i + 1 || mprotect(page, getpagesize(), PROT_READ | PROT_WRITE))
            return 1;
    }
    printf("%d protected polls resumed, 1000 readable polls passed\n", (int)hits);
    return 0;
}

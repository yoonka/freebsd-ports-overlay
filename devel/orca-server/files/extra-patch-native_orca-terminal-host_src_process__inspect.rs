orcad asks orca-terminal-host for each terminal's tty, its foreground
process name and whether the shell has children, and compares process
start times so that a reused pid is not taken for the process it had.
Upstream implements these for Linux (/proc) and macOS, and elsewhere they
return nothing. Implement them for FreeBSD with the kern.proc sysctl,
which ps(1) reads, and ptsname_r(3). Also run the inspection unit test on
FreeBSD and add one for the child check. Applied in post-patch, from
${WRKDIR}.

--- native/orca-terminal-host/src/process_inspect.rs.orig
+++ native/orca-terminal-host/src/process_inspect.rs
@@ -95,12 +95,103 @@
     (before == after && saw_any_task).then_some(false)
 }
 
-#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux"))))]
+#[cfg(target_os = "freebsd")]
+fn kinfo_proc_for_pid(pid: u32) -> Option<libc::kinfo_proc> {
+    if pid == 0 || pid > i32::MAX as u32 {
+        return None;
+    }
+    let mib = [
+        libc::CTL_KERN,
+        libc::KERN_PROC,
+        libc::KERN_PROC_PID,
+        pid as libc::c_int,
+    ];
+    // SAFETY: kinfo_proc is a plain C struct valid when zero-initialized.
+    let mut info: libc::kinfo_proc = unsafe { std::mem::zeroed() };
+    let size = std::mem::size_of::<libc::kinfo_proc>();
+    let mut len: libc::size_t = size;
+    // SAFETY: sysctl writes at most `len` bytes into `info` and stores the length written in `len`.
+    let rc = unsafe {
+        libc::sysctl(
+            mib.as_ptr(),
+            mib.len() as libc::c_uint,
+            (&mut info as *mut libc::kinfo_proc).cast::<libc::c_void>(),
+            &mut len,
+            std::ptr::null(),
+            0,
+        )
+    };
+    (rc == 0 && len == size && info.ki_structsize as usize == size).then_some(info)
+}
+
+#[cfg(target_os = "freebsd")]
+pub fn process_name_for_pid(pid: u32) -> Option<String> {
+    let info = kinfo_proc_for_pid(pid)?;
+    // SAFETY: the kernel NUL-terminates ki_comm within its COMMLEN + 1 bytes.
+    let name = unsafe { std::ffi::CStr::from_ptr(info.ki_comm.as_ptr()) };
+    let name = name.to_string_lossy().trim().to_string();
+    (!name.is_empty()).then_some(name)
+}
+
+#[cfg(target_os = "freebsd")]
+pub fn has_child_processes_verified(pid: u32, expected_identity: Option<u64>) -> Option<bool> {
+    if pid == 0 || pid > i32::MAX as u32 {
+        return None;
+    }
+    let before = process_start_identity(pid)?;
+    if expected_identity.is_some_and(|exp| before != exp) {
+        return None;
+    }
+    let mib = [libc::CTL_KERN, libc::KERN_PROC, libc::KERN_PROC_PROC];
+    let size = std::mem::size_of::<libc::kinfo_proc>();
+    let mut needed: libc::size_t = 0;
+    // SAFETY: with a NULL buffer sysctl only stores the length it needs in `needed`.
+    let rc = unsafe {
+        libc::sysctl(
+            mib.as_ptr(),
+            mib.len() as libc::c_uint,
+            std::ptr::null_mut(),
+            &mut needed,
+            std::ptr::null(),
+            0,
+        )
+    };
+    if rc != 0 {
+        return None;
+    }
+    // Room for processes started between the two calls.
+    let mut procs: Vec<libc::kinfo_proc> = Vec::with_capacity(needed / size + 64);
+    let mut len: libc::size_t = procs.capacity() * size;
+    // SAFETY: sysctl writes at most `len` bytes into the vector's spare capacity.
+    let rc = unsafe {
+        libc::sysctl(
+            mib.as_ptr(),
+            mib.len() as libc::c_uint,
+            procs.as_mut_ptr().cast::<libc::c_void>(),
+            &mut len,
+            std::ptr::null(),
+            0,
+        )
+    };
+    if rc != 0 || len % size != 0 {
+        return None;
+    }
+    // SAFETY: sysctl initialized the first `len / size` entries.
+    unsafe { procs.set_len(len / size) };
+    if procs.iter().any(|p| p.ki_structsize as usize != size) {
+        return None;
+    }
+    let has_children = procs.iter().any(|p| p.ki_ppid == pid as libc::pid_t);
+    let after = process_start_identity(pid)?;
+    (before == after).then_some(has_children)
+}
+
+#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux", target_os = "freebsd"))))]
 pub fn process_name_for_pid(_pid: u32) -> Option<String> {
     None
 }
 
-#[cfg(not(any(target_os = "macos", target_os = "linux")))]
+#[cfg(not(any(target_os = "macos", target_os = "linux", target_os = "freebsd")))]
 #[allow(dead_code)]
 pub fn has_child_processes_verified(_pid: u32, _expected_identity: Option<u64>) -> Option<bool> {
     None
@@ -144,7 +235,17 @@
     after_comm.split_whitespace().nth(19)?.parse::<u64>().ok()
 }
 
-#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux"))))]
+#[cfg(target_os = "freebsd")]
+pub fn process_start_identity(pid: u32) -> Option<u64> {
+    let info = kinfo_proc_for_pid(pid)?;
+    Some(
+        (info.ki_start.tv_sec as u64)
+            .wrapping_mul(1_000_000)
+            .wrapping_add(info.ki_start.tv_usec as u64),
+    )
+}
+
+#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux", target_os = "freebsd"))))]
 pub fn process_start_identity(_pid: u32) -> Option<u64> {
     None
 }
@@ -186,7 +287,7 @@
     (!name.is_empty()).then(|| name.to_string())
 }
 
-#[cfg(target_os = "linux")]
+#[cfg(any(target_os = "linux", target_os = "freebsd"))]
 pub fn pty_slave_path(master_fd: RawFd) -> Option<String> {
     let mut buf = [0 as libc::c_char; 128];
     // SAFETY: ptsname_r writes a NUL-terminated slave device path into `buf` of length `buf.len()`.
@@ -200,7 +301,7 @@
     (!name.is_empty()).then(|| name.to_string())
 }
 
-#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux"))))]
+#[cfg(all(unix, not(any(target_os = "macos", target_os = "linux", target_os = "freebsd"))))]
 pub fn pty_slave_path(_master_fd: RawFd) -> Option<String> {
     None
 }
@@ -494,7 +595,7 @@
     false
 }
 
-#[cfg(all(test, any(target_os = "macos", target_os = "linux")))]
+#[cfg(all(test, any(target_os = "macos", target_os = "linux", target_os = "freebsd")))]
 mod tests {
     use super::*;
 
@@ -505,5 +606,23 @@
         let start = process_start_identity(pid);
         assert!(start.is_some());
         assert_eq!(start, process_start_identity(pid));
+    }
+
+    #[cfg(target_os = "freebsd")]
+    #[test]
+    fn sees_children_and_names_them() {
+        let mut child = std::process::Command::new("/bin/sleep")
+            .arg("30")
+            .spawn()
+            .expect("spawn sleep");
+        let me = std::process::id();
+        assert_eq!(has_child_processes_verified(me, None), Some(true));
+        let start = process_start_identity(me);
+        assert_eq!(has_child_processes_verified(me, start), Some(true));
+        assert_eq!(has_child_processes_verified(me, start.map(|s| s + 1)), None);
+        assert_eq!(process_name_for_pid(child.id()).as_deref(), Some("sleep"));
+        assert_eq!(has_child_processes_verified(child.id(), None), Some(false));
+        let _ = child.kill();
+        let _ = child.wait();
     }
 }

#include <JavaScriptCore/VM.h>
#include <JavaScriptCore/AOTCodeSites.h>

using namespace JSC;

// Same order as the nine differing facts in the three measured SDKs.
extern "C" const unsigned layout[] = {
    AOT::sizeOfLoopPoll,
    __builtin_offsetof(Heap, cellSpace),
    __builtin_offsetof(VM, m_asyncContextTrackingEnabled),
    __builtin_offsetof(VM, targetMachinePCAfterCatch),
    __builtin_offsetof(VM, targetMachinePCForThrow),
    VM::callFrameForCatchOffset(),
    VM::offsetOfAOTState(),
    VM::offsetOfOrderedHashTableDeletedValue(),
    VM::offsetOfOrderedHashTableSentinel(),
};

When exec fails in the forked child, orca-terminal-host reports the
child's errno to orcad. Upstream reads errno on Linux and macOS and
reports EIO elsewhere; FreeBSD's is __error(), as on macOS. Applied in
post-patch, from ${WRKDIR}.

--- native/orca-terminal-host/src/unix_pty.rs.orig
+++ native/orca-terminal-host/src/unix_pty.rs
@@ -366,7 +366,7 @@
 
 #[inline]
 unsafe fn last_errno() -> i32 {
-    #[cfg(target_os = "macos")]
+    #[cfg(any(target_os = "macos", target_os = "freebsd"))]
     {
         *libc::__error()
     }
@@ -374,7 +374,7 @@
     {
         *libc::__errno_location()
     }
-    #[cfg(not(any(target_os = "macos", target_os = "linux")))]
+    #[cfg(not(any(target_os = "macos", target_os = "linux", target_os = "freebsd")))]
     {
         libc::EIO
     }

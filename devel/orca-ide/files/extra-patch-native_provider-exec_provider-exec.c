provider-exec sweeps a CLI's process tree only on Linux and macOS, and
elsewhere stubs sweep_tree() out. Since 1.4.280 tree_absent() also calls
probe_known_members(), which exists only with the sweep, unconditionally.
Add the matching stub: without the sweep no member is ever known, so it is
never reached. Applied in post-patch, from ${WRKDIR}.

--- native/provider-exec/provider-exec.c.orig
+++ native/provider-exec/provider-exec.c
@@ -1519,6 +1519,12 @@
     (void)w;
     (void)signal_number;
     (void)group_gone;
+    return 0;
+}
+
+static int probe_known_members(struct watcher *w, int signal_number) {
+    (void)w;
+    (void)signal_number;
     return 0;
 }
 #endif

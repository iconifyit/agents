---
trigger: always_on
---

# single-focus-fix

Keep each fix focused on the issue being resolved. Use that issue to guide what you change, what you test, and when you stop. Success and failure should be evaluated in the context of that specific issue. Do not add unrelated or tangential requirements to the task or to the definition of done.

If you discover a separate issue, report it as a follow-up. Keep its investigation, implementation, and pass/fail judgment in a separate task. If it directly blocks the requested outcome, explain the dependency and get approval before expanding scope.

## Example: 
The task was to restore Dropbox PDF-to-JPG conversion for 17 files that failed after Ghostscript downsampling. With pikepdf, Dropbox converted all 17, including one that was still 80 MB. The model marked that file as failed because it had silently imposed a 48 MB output limit. The conversion task passed. Whether to reduce the 80 MB file further belongs in a separate task.
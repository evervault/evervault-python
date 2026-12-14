---
"evervault-python": patch
---

Fix `TypeError: 'module' object is not callable` when an API response body is not valid JSON. The request's error handler now raises the correct Evervault error.

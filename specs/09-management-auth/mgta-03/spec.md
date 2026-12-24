# MGTA-03 · Management authorization

As a manager, I can verify my access before opening protected screens. The approved MGT-02–04 criteria apply.

| ID | Given | When | Then |
| --- | --- | --- | --- |
| MA-01 | A verified manager | GET /v1/me runs | Return 200 and the management role. |
| MA-02 | Missing or invalid credentials, or a verified non-manager | Management access is requested | Return 401 for invalid sessions or 403 for unauthorized users. |
| MA-03 | Provider timeout or outage | A protected request arrives | Withhold access and return a sanitized 503. |

The scope is FastAPI session verification. The login UI follows in MGTA-04.

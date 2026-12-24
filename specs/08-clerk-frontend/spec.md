# Clerk frontend setup

As a ReKarachi visitor, I can sign in or sign up from the existing header and access my Clerk account controls after signing in.

| ID | Given | When | Then |
| --- | --- | --- | --- |
| CL-FE-01 | A signed-out visitor | They open the homepage | The page is public and shows Sign in and Sign up. |
| CL-FE-02 | A current Clerk session | The visitor opens the homepage | The account control replaces the signed-out controls and supports sign-out. |
| CL-FE-03 | Next.js 16 and Cache Components | The project builds and requests the homepage | Clerk runs through proxy.ts and the request-dependent controls render inside Suspense. |

Use the existing Clerk application and local credentials. Keep the current brand and API status. Static assets remain public. Backend token verification, management roles and protected workflows are outside this slice. An unresolved session can leave the controls empty while the shell renders. Key configuration errors are diagnosed locally without disclosing key values.

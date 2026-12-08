# Local knowledge base

Add trusted agricultural extension documents as `.md` or `.txt` files in this folder. Each file may begin with optional metadata lines, followed by a blank line and the document text:

```text
title: Mango anthracnose field guide
publisher: Example agricultural extension service
url: https://example.org/guide

Put the trusted document text here. Long documents are split into passages automatically.
```

Only add sources you have permission to use and that you trust. Retrieved passages are treated as untrusted text by the recommendation prompt.
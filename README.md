# TFT Display Intelligence Hub

Daily TFT and display technology headline collector, static dashboard, and optional email digest. No paid AI service is required. **This is an RSS headline aggregator, not an AI-generated technical analysis service.** Links may go through Google News redirects. News coverage is not guaranteed to be complete.

## Deployment
1. Create a **public** GitHub repository and upload all files, including the hidden `.github/workflows/daily.yml` file, preserving folders. Do not upload passwords or API keys.
2. In repository **Settings > Pages**, choose **Deploy from a branch**, select `main` and `/docs`, then Save. GitHub will provide the website address.
3. In **Settings > Secrets and variables > Actions > Secrets**, add `RESEND_API_KEY`, `EMAIL_FROM` (a sender address/domain approved by Resend), and `EMAIL_TO` (your recipient email). Sign up with Resend and configure sender verification as required by their service. Never put secrets in source files.
4. Optionally set the Actions **variable** `WEBSITE_URL` to your Pages website address.
5. In **Actions > Daily TFT news > Run workflow**, manually trigger the first update. Check the workflow log and website. The daily schedule requests 08:00 IST (02:30 UTC), but GitHub may run it late.
6. Test email delivery. If email secrets are absent, the website still updates. Email sends only when new headlines are found; it does not send an empty daily email.

## Notes
- News source: observed Google News RSS search feed URLs, which are undocumented and may change. For personal non-commercial reading only; check feed terms before republishing or commercial use.
- The website displays headline, source, publication date, category and article link. It does **not** reproduce full articles or invent summaries.
- The collector retains up to 600 recent articles, deduplicated by normalised headline. It emails up to 15 new headlines per run.
- If a feed fails, the collector logs it and continues with other feeds. Email API failure will fail the workflow after the JSON is written, so resolve credentials and re-run.
- GitHub Pages is publicly visible. Do not store private content in the published files.
- Sources: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run ; https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site ; https://resend.com/docs/api-reference/emails/send-email

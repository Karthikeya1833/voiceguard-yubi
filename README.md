Problem Statement 4 – AI Voice Agent Safety & Invariant Verification

VoiceGuard is an AI-powered safety verification platform designed to audit autonomous financial voice agents operating at a scale of 100,000 daily calls. It addresses critical risks such as sensitive data leakage, unauthorized financial disclosures, misleading investment claims, prompt injection, customer coercion and regulatory policy violations.

The system implements 12 deterministic safety invariants, parallel call processing, persistent audit records and automated PASS, REVIEW and FAIL classifications. It features an interactive 3D call-risk visualization, an audit investigation workspace, human review workflows and a Groq-powered AI Copilot that explains safety findings using existing audit data.

The solution has been evaluated using 46 automated tests, a 100,000-call synthetic benchmark and a 20,000-call adversarial stress benchmark. It is containerized using Docker and publicly deployed on Render.

Live application: https://voiceguard-yubi.onrender.com

GitHub: https://github.com/sagarml4949/voiceguard-yubi

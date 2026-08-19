# Phase 4: Automation and Scaling - "What's Next"

We have successfully hardened the security, implemented the multi-tab dashboard, and prepared the AWS deployment suite. The next phase focuses on operationalizing the video production pipeline and scaling the audience.

## User Review Required

> [!IMPORTANT]
> To proceed with Phase 4, please confirm:
> 1.  **Magic Box Retention**: Have you published the "Magic Box" video and seen the 30-day retention data? (Target: 35%+).
> 2.  **MLA Eligibility**: Can you confirm if your YouTube Studio shows the "Audio Tracks" option under video subtitles for a new upload?
> 3.  **Deployment**: Are you ready to proceed with the actual AWS Lightsail setup, or should we focus on local pipeline automation first?

## Proposed Next Steps

### 1. Operationalize the Pipeline (Stage 0-1)
*   **Manual "Sync Now" Button Implementation**: Fully connect the dashboard "Sync" buttons to the `toto/app/sync_engine.py` background worker.
*   **Magic Box Monitoring**: Implement a specific monitor for the Magic Box video performance to trigger Stage 1 automatically if targets are met.
*   **Automated Retries**: Add logic to `sync_engine.py` to automatically retry failed stages (e.g., failed image generation) with exponential backoff.

### 2. Multi-Language Audio (MLA) Pre-rollout
*   **Timing Constraint Validation**: Build the tool to compare `SongAnalysis` objects between languages to ensure perfect visual sync.
*   **Track Generator**: Implement the native generation of Hindi/English versions of the Telugu tracks using the same `SongSpec`.
*   **Studio Verification Tool**: A simple script to help you verify if the MLA feature is active on your channel.

### 3. Production Deployment Execution
*   **GoDaddy & SSL Activation**: Execute the final DNS switch and Certbot SSL activation on your AWS instance.
*   **GitHub Action for CI/CD**: Set up a simple GitHub Action to deploy your code to Lightsail every time you push to the `main` branch.

### 4. Audience Retention Dashboard (Stage 0)
*   **Retention Tracking**: Add a dedicated "Retention" chart to the Analytics tab to visualize the 35% target vs. real performance.
*   **Stage 0 Retention Measurement**: Automated daily fetch of YouTube retention metrics for the latest 10 videos.

## Technical Details
*   **Sync Engine**: Move from simulated sync to real calls to `upload.py` and `youtube_stats.py`.
*   **MLA Validation**: Python script using `audio_analysis` to check BPM and chorus onset drift (±250ms tolerance).
*   **CI/CD**: `toto/deploy/full_deploy.sh` integration with GitHub Actions using SSH keys.

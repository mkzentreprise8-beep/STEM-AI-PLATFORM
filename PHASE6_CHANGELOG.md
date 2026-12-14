# STEM 0.10.17 — Phase 6: Intelligence Evolution

## Delivered
- Centralized STEM Academy progress per authenticated user in SQLite/PostgreSQL.
- Existing certificates are returned with learner identity so the certificate view can be restored on another device.
- Optional learner profile: interests, level, learning goals and explicit personalization consent.
- The opted-in profile is passed to the brain as untrusted context and may guide explanation level/examples only.
- Users can delete their learning profile.
- Voluntary positive/negative response feedback is stored for quality evaluation.
- Admin intelligence page displays feedback and learning activity indicators.
- Fixed the Academy certificate score check to compare against the course answer count.
- Added non-destructive table creation/migration for existing databases.

## Important limits
- Feedback is evaluation data; it does not automatically retrain or modify the AI model.
- Knowledge acquisition from external sources, source verification, RAG/indexing and controlled model updates remain future work.
- PostgreSQL DDL is prepared for compatibility but was not tested against a live PostgreSQL server in this environment.
- No Render deployment or production-browser test has been performed.

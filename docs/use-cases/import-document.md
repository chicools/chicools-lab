# Use case: import a document

Goal: turn a dropped file into a note in one agent's vault, without touching another repo.

## Steps

1. Drop the source into the agent's inbox, e.g. `agents/software-engineering/raw/drop.pdf`. The filename may be a dummy — it is ignored for naming.
2. Check the inbox once:

   ```sh
   curl "http://127.0.0.1:8088/raw/status?repo_id=software-engineering"
   ```

3. Ingest it:

   ```sh
   curl -X POST http://127.0.0.1:8088/ingest \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering", "raw_filename": "drop.pdf"}'
   ```

4. On success:
   - the file's SHA-256 hash keys an entry in `raw/processed.json` (`raw_filename`, `hash`, `processed_date`, `output_note`, `status`),
   - the raw file moves to `raw/processed/`,
   - the output note name is the topic slug from the content (not the dummy filename), and the note is written flat into `wiki/`, conforming to `ontology.md` (node types, relations, tags) and linking to its neighbours.
5. Lint, then commit `wiki/` (only `wiki/` is committed):

   ```sh
   curl -X POST http://127.0.0.1:8088/lint \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering"}'
   ```

## Notes

- Always send `repo_id`; repos are never mixed.
- `raw/` and `reviews/` stay local (gitignored). Do not commit them.

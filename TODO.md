# TODO: Fix /remake Command Issues

## Completed Tasks
- [x] Fix search embed field name length issue (truncate title to 200 chars)
- [x] Fix /remake re-download logic (allow creating folder if missing)

## Summary of Changes
- **src/bot.py**: Truncated video titles in search results to avoid exceeding Discord's 256 character limit for embed field names.
- **src/services/queue_manager.py**: Changed re-download logic to create folder if missing, and added notification when no URL is available for re-download.

## Testing Needed
- Test /video search with keywords that return many results (e.g., "roblox")
- Test /remake on videos where the file is missing from the folder
- Verify notifications are sent properly on errors and successes

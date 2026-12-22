---
description: Seed realistic dummy expenses for a specific user
argument-hint: "<user_id> <count> <months>"
allowed-tools: Read, Bash(python3:*), AskUserQuestion
---

Read database/db.py to understand the expenses table 
schema, the db connection pattern, and the database 
file name.

User input: $ARGUMENTS

## Step 1 — Parse arguments

Extract from $ARGUMENTS:
- user_id — integer
- count — integer, number of expenses to create
- months — integer, how many past months to spread them across

If any argument is missing or not a valid integer, stop and say:
"Usage: /seed-expenses <user_id> <count> <months>
Example: /seed-expenses 1 50 6"

## Step 2 — Verify user exists

Before generating anything, confirm the user_id exists 
in the users table. If not, stop and say:
"No user found with id <user_id>."

## Step 3 — Generate expenses (do not insert yet)

Write and run a Python script that generates the expenses 
and saves them to a JSON file in the session scratchpad 
directory. It must NOT write anything to the database. 
The script:

1. Spreads expenses randomly across the past <months> months
2. Uses these categories with realistic Indian descriptions 
   and amounts (₹):
   - Food: 50–800
   - Transport: 20–500
   - Bills: 200–3000
   - Health: 100–2000
   - Entertainment: 100–1500
   - Shopping: 200–5000
   - Other: 50–1000
3. Distributes categories roughly proportionally 
   (Food most common, Health and Entertainment least)
4. Prints a preview:
   - Total count and total amount (₹)
   - The date range they span
   - Count and total per category
   - Every record if count is 20 or fewer, otherwise a 
     sample of 10

## Step 4 — Checkpoint: ask for approval

Show the preview to the user, then use AskUserQuestion to 
ask whether to insert these expenses for user <user_id>, 
with these options:
- Insert — add these expenses to the database
- Regenerate — generate a new set and ask again
- Cancel — stop without changing the database

Do not insert until the user approves. If they choose 
Regenerate, go back to Step 3. If they choose Cancel, stop 
and say nothing was inserted.

## Step 5 — Insert the approved expenses

Only after approval, write and run a Python script that 
reads the approved JSON file (insert exactly those rows — 
do not regenerate) and:

1. Uses the db connection pattern from db.py — do not 
   hardcode the database filename
2. Uses parameterised queries only — no string formatting in SQL
3. Inserts all expenses in a single transaction — 
   roll back everything if any insert fails

## Step 6 — Confirm

Print:
- How many expenses were inserted
- The date range they span
- A sample of 5 inserted records

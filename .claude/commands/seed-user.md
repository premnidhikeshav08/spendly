---
description: Create a single dummy user in the database
allowed-tools: Read, Bash(python3:*), AskUserQuestion
---

Read database/db.py to understand the users table 
schema and the get_db() helper.

## Step 1 — Generate (do not insert yet)

Write and run a Python script using Bash that:

1. Generates a realistic random Indian user using your 
   own knowledge of common Indian names across regions:
   - Name: a realistic Indian first + last name
   - Email: derived from the name with a random 2-3 digit 
     number suffix (e.g. rahul.sharma91@gmail.com)
   - Password: "password123" (to be hashed with werkzeug's 
     generate_password_hash at insert time)

2. Checks if the generated email already exists in the 
   users table. If it does, regenerate until unique.

3. Prints the generated name and email. It must NOT write 
   anything to the database.

## Step 2 — Checkpoint: ask for approval

Show the generated user (name, email, password "password123"), 
then use AskUserQuestion to ask whether to insert it, with 
these options:
- Insert — add this user to the database
- Regenerate — generate a different user and ask again
- Cancel — stop without changing the database

Do not insert until the user approves. If they choose 
Regenerate, go back to Step 1. If they choose Cancel, stop 
and say no user was created.

## Step 3 — Insert the approved user

Only after approval, write and run a Python script that:

1. Inserts exactly the approved name and email, with the 
   password hashed via generate_password_hash and created_at 
   set to the current datetime, using the same get_db() 
   pattern found in db.py and a parameterised query.
2. Re-checks the email is still unique right before inserting; 
   if it was taken in the meantime, stop and report it instead 
   of inserting a different user.
3. Prints confirmation:
   - id
   - name
   - email

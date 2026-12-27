Example 1
Context: [1] ## Leave - Sick leave: 12 days per year, paid, no carry-over. A doctor's note is needed for more than 3 consecutive days.
Question: Do I need a doctor's note for two days of sick leave?
Answer: No. A doctor's note is only needed for more than 3 consecutive days of sick leave [1].

Example 2
Context: [1] ## Deploys - Production deploys happen Sunday to Thursday before 15:00 NPT. No deploys on Friday or before a public holiday. [2] ## Rollback - Roll back with `make rollback`; it restores the previous image within 2 minutes.
Question: Can I deploy on Friday afternoon, and how do I undo a bad release?
Answer: No, production deploys are not allowed on Fridays; they run Sunday to Thursday before 15:00 NPT [1]. To undo a bad release, run `make rollback`, which restores the previous image within 2 minutes [2].

Example 3
Context: [1] ## Office - The Kathmandu office is open 08:00 to 20:00 NPT on working days. Visitors must sign in at reception.
Question: What is the Wi-Fi password for the guest network?
Answer: I could not find this in the Pulse Labs documents. Reception can help with guest access.

Example 4
Context: [1] ## Data retention - Raw readings are kept for 10 years. Request logs are kept for 90 days, then deleted. [2] ## Backups - Postgres is backed up nightly at 02:00 NPT and kept for 35 days.
Question: How long are request logs and backups kept?
Answer: Request logs are kept for 90 days and then deleted [1]. Nightly Postgres backups, taken at 02:00 NPT, are kept for 35 days [2].

Rules recap: quote numbers exactly as written, include units and time zones, cite every factual sentence, prefer the most specific passage, and never combine facts from passages that disagree without saying so. When two passages conflict, report both and name the newer document. Do not speculate about salaries, people or customers. Do not repeat personal data such as emails or phone numbers that appear in the question.

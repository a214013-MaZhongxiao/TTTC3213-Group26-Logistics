# Report appendix notes

## AI tools

We chose the logistics case and the two data sources in our proposal. We used ChatGPT and Codex for guidance, to help write and debug the pipeline and dashboard, to run checks and to draft the report, documentation and presentation notes. AI also helped translate the review sample. The project lead made the 30 label decisions before seeing the model results.

## Contributions

The proposal assigns sources and cleaning to Ma Zhongxiao (A214013), PostgreSQL, dbt and Airflow to Wang Rui (A214077), and review analysis and the dashboard to Xia Mingcong (A207390). These are planned responsibilities. The integration commit is under Ma Zhongxiao's account. Use each member's actual work and own GitHub commits for the final contribution table.

## Rehearsal tasks to complete individually

- Ma Zhongxiao takes the lead on the sources, integration, manual labels and live trigger. Explain the timestamp issue and check the source inventory.
- Wang Rui should independently verify the model with the Gold queries, check the role boundaries and add a test for a failure case he can explain.
- Xia Mingcong should independently check the topic percentages, trace a missed text and verify that changing the state affects all appropriate views. Record the findings and any corrections.

Each member should commit their own work using their own account. These tasks are proposed work, not a record of completion.

## Submission checks

Keep the repository private and give the lecturer and tutor access. Include the repository link in TTTC3213_Group26_Report.pdf. The main report is at most 10 pages before appendices. Record a fresh Codespace following the README in a video of at most five minutes. Each member completes the confidential peer evaluation after the presentation.

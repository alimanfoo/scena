# Eval records

This branch holds the records of Scena's evals, which `evals/run.py` on
main writes. Each eval has a folder, which holds a record for each skill
and harness, `<skill>-<harness>.md`, and the prompts that an author wrote
in each run of an eval of `scena:author`, `author-<harness>-<n>.scena.xml`.
Each record gives the commit of main that its runs measured.

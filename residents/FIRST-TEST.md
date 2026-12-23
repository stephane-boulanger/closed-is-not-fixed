# The first AI test: what each agent was told

Four agents (Claude Sonnet 5.6) each played 100 residents, on 400 requests. They gave one number per resident, saved in [`first-test.csv`](first-test.csv). The result is in [`PROTOCOL.md`](../PROTOCOL.md): the AI residents ranked people less well than the simple list.

The task, word for word, with the file path shortened:

> Read exactly one file, sheet_1.txt, and no other file. Use no other tool than reading that file; do not search, compute or look for answers anywhere.
>
> It lists 100 real service requests sent by residents of an American city, one per line. The city marked every one of them as closed, then sent the resident a short satisfaction survey. For each line, become that resident: picture what you asked for, how long it took, what you probably see in your street now that the city says it is closed, and how you feel. Then give the chance, from 0 to 100, that this resident answers "Unsatisfied" or "Very Unsatisfied". Judge each line on its own and use the whole range when it is justified. Return all 100 ids with their chance.

One agent renumbered its sheet from 1 to 100. Its answers were thrown away before any score was computed, and a new agent got the same sheet. The text about playing the residents was the same. But the new agent was told to copy the ids exactly, from 301 to 400, and to write its answers to a file instead of returning them.

The four sheets are not published, because they hold exact dates. Each line gave the type of request, the team, the department, app or website, when it was sent, when it was closed and the planned date. No request number, district or address, and no past answers.

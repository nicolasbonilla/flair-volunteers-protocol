# The programs that ran on free machines (plans of December 23, 2026)

The study ran on rented machines with `cloud/vm_scans.sh`. The scans of `posthoc/SCANNER_PLAN.md` and `posthoc/GROUPS_PLAN.md` ran on free Kaggle
machines without a graphics card, with the same tools, model files, commands, and versions. Three things differ:

- Docker does not start there, so the containers are unpacked, layer by layer and checked by digest, and the programs run inside the unpacked folder.
- The study used a swap file. These machines do not allow one, so WMH-SynthSeg keeps its largest blocks in a file through `respaldo.c`.
- Each tool of one scan may run in a different job. The alignment and the regions are computed once, by the job that runs FLAMeS, and reused.

`posthoc/SCANNER_NOTE_3.md` gives the check made before any new image was downloaded: how far the decisions and maps of two study scans came out again.

| File | What it does |
|---|---|
| `lote.py` | Divides the scans among jobs and writes each one: the settings, followed by `cuerpo_lote.py` |
| `cuerpo_lote.py` | Runs on the machine: downloads each scan and checks its checksum, runs the tools, writes one row per scan and tool and the maps |
| `respaldo.c` | Keeps large blocks of memory in a file; it touches no calculation |
| `tls.py`, `cuerpo_tls.py` | The same for TimeLesSeg |
| `cola.py`, `enviar.py` | Send the jobs in order and download what they wrote |
| `junta2.py`, `junta_sin_mapas.py` | Join the rows and maps of all jobs into the files that `posthoc/scanners.py` and `posthoc/groups.py` count; the second runs the first without the jobs that only return maps (MS3SEG) |
| `*.capas.json` | The layers of the three containers, with their digests |
| `requirements.lock`, `tls_requirements.lock` | Every package of the two environments, with its version |

The programs are published as they ran, with three changes: the account name (now `<account>`), the author's local folder, and the description at
the top of each file, now in English. The names of the files and most comments are in Spanish. Running them needs an account of your own, a
FreeSurfer licence in a private data set, and, for the scans of the study, the stored alignments, which are not published because of their size.
`lote.py` and `tls.py` stop unless they find the file with the author's approval of the plan; those two files are records of the author and are
not published.

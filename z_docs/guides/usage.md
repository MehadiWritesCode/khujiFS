# Usage

Use a throwaway folder first: delete, move and copy act on real files (delete goes to the Recycle Bin).

## Tell the tool which folders to use

```powershell
python scripts\fileop.py scan D:\path\to\folder                 # sandbox.db (default)
python scripts\fileop.py --db real.db scan D:\path\to\folder     # your own database
```

`--db` goes before `scan`. Folders are remembered; on start-up the apps re-scan them.

## Run

```powershell
python scripts\desktop.py                  # native window
python scripts\serve.py                    # browser at http://127.0.0.1:8000
python scripts\chat.py                     # command line
python scripts\desktop.py --db real.db     # another database
```

## Hybrid search

```powershell
python scripts\build_embeddings.py --db sandbox.db --model intfloat/multilingual-e5-small
python scripts\desktop.py --search hybrid
python scripts\desktop.py --search hybrid --auto-build   # rebuild a stale index at start-up (slow)
```

If the index is missing or stale, the app uses keyword search and says why. In the web UI see `/api/info`.

## Commands to type

```
find <topic>              content search
where is <file name>      filename search
copy <file> to <folder>   preview, then confirm with yes
move <file> to <folder>   preview, then confirm with yes
delete <file name>        preview, then type the exact file name
```

## Benchmark

```powershell
python scripts\run_benchmark.py --method keyword
python scripts\run_benchmark.py --method dense --model intfloat/multilingual-e5-small
python scripts\run_benchmark.py --method hybrid --model intfloat/multilingual-e5-small --translit auto-expand
python scripts\sweep_weights.py
python scripts\eval_intent.py
python scripts\eval_intent.py --file datasets\intent\commands_heldout.csv
```

`--translit` accepts `none | replace | expand | auto-replace | auto-expand`.

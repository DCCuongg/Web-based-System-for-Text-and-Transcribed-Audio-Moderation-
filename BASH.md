```bash
PYTHONIOENCODING=utf-8 python3 -c '
import subprocess, pathlib
files = set(subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard"]).decode("utf-8").splitlines())
root = pathlib.Path(".")
def tree(dir_path, prefix=""):
    entries = [e for e in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
               if any(e.relative_to(root).as_posix() == f or f.startswith(e.relative_to(root).as_posix() + "/") for f in files)]
    for i, e in enumerate(entries):
        is_last = (i == len(entries) - 1)
        c = "└── " if is_last else "├── "
        p = "    " if is_last else "│   "
        print(f"{prefix}{c}{e.name}")
        if e.is_dir():
            tree(e, prefix + p)
print(f"{root.resolve().name}/")
tree(root)
'

```

```bash
git diff HEAD > changes.patch
```

```bash
git reset HEAD source_code_export.txt 2>/dev/null; rm -f source_code_export.txt

git grep -Il "" -- \
  ':!source_code_export.txt' \
  ':!*.gitignore' \
  ':!scripts/sql/*seed*.sql' \
  ':!data/*' \
  ':!models/*' \
  ':!*.npz' \
  ':!*.pkl' \
  ':!*.parquet' \
  ':!*.png' \
  ':!*.jpg' \
  ':!*.ico' \
  | while IFS= read -r file; do
      echo "=========================================="
      echo "FILE: $file"
      echo "=========================================="
      cat "$file"
      echo -e "\n"
    done > source_code_export.txt

grep -c "^FILE: " source_code_export.txt
```

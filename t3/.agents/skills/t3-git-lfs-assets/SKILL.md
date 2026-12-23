---
name: t3-git-lfs-assets
description: Track large game art binaries with Git LFS, verify LFS pointers, and use file locks for assets that cannot be merged.
---

# Git LFS for game assets

1. Check the project's asset policy, current `.gitattributes`, and remote LFS support. Put required large binaries such as layered art, native scene files, or source audio in LFS where the project calls for it. Keep text metadata and commonly reviewed scene or prefab text in Git. Exclude reproducible caches and exports via the repo's ignore rules.
2. Add a scoped tracking pattern with `git lfs track` and stage `.gitattributes` with the assets. For an existing file that needs conversion in the next commit, re-stage that path with `git add --renormalize -- <path>` and inspect the staged blob. Plan any history migration separately because it rewrites commit IDs.
3. Where the remote supports locks and the team uses them, mark the agreed pattern with `git lfs track --lockable`. Check `git lfs locks`, acquire `git lfs lock <path>` before editing, and use `git lfs unlock <path>` when collaborators can take over. Respect locks that belong to others.

## Checklist

- Check `git check-attr filter diff merge lockable -- <path>` and confirm the staged asset is a pointer with `git show :<path> | git lfs pointer --check --stdin`.
- Check that a fresh checkout can fetch and open the asset. Enable LFS checkout for builds that consume it and keep its importer metadata with the asset.
- Check remote storage, transfer limits, and lock support before adopting a new pattern widely.

See the Git LFS [tracking](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-track.adoc), [locking](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-lock.adoc), and [pointer](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-pointer.adoc) manuals.

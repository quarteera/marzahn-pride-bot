#!/bin/bash
set -e

# Step 1: Rebuild docs
make -C docs html

# Step 2: Prepare a temp worktree
rm -rf /tmp/marzahn-docs
# Remove the worktree if it's already registered but missing
git worktree prune
git worktree add /tmp/marzahn-docs gh-pages

# Step 3: Copy built HTML to temp worktree
rm -rf /tmp/marzahn-docs/*
cp -r docs/_build/html/* /tmp/marzahn-docs/
touch /tmp/marzahn-docs/.nojekyll  # prevent GitHub Jekyll interference

# Step 4: Commit and push
cd /tmp/marzahn-docs
git add .
git commit -m "Update docs"
git push

# Step 5: Clean up
cd -
git worktree remove /tmp/marzahn-docs

#!/usr/bin/env bash
# Build the release zip for gnome-look.org / GitHub, and optionally publish a GitHub release.
#
# Usage: ./make-release.sh VERSION [--notes FILE] [--publish]
#
#   VERSION        e.g. 1.2 (no leading "v")
#   --notes FILE   Markdown you write for the "Changes" part of the release notes, e.g.
#                  "- Red Alert now ..." bullets. Without it, the commit subjects since
#                  the last tag are listed. Untracked files don't block a release, so
#                  the notes file can sit in the project folder (don't commit it).
#   --publish      Also commit the README version bump, tag vVERSION, push, and create
#                  the GitHub release with the zip attached. Without it nothing leaves
#                  this machine: the zip and the notes are only written to dist/.
#
# The zip unpacks to a single lcars-theme/ folder, built with `git archive` from the
# committed tree, so it matches the tag exactly and keeps the executable bits.
set -euo pipefail

die()  { echo "make-release: $*" >&2; exit 1; }
info() { echo "==> $*"; }

VERSION=""; NOTES_FILE=""; PUBLISH=0
while [[ $# -gt 0 ]]; do
  case $1 in
    --notes)   [[ $# -ge 2 ]] || die "--notes needs a file"; NOTES_FILE=$2; shift 2 ;;
    --publish) PUBLISH=1; shift ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*)        die "unknown option $1" ;;
    *)         [[ -z $VERSION ]] || die "only one VERSION allowed"; VERSION=$1; shift ;;
  esac
done
[[ -n $VERSION ]] || die "usage: $0 VERSION [--notes FILE] [--publish]"
[[ $VERSION =~ ^[0-9]+(\.[0-9]+)+$ ]] || die "VERSION must look like 1.2 (got '$VERSION')"
if [[ -n $NOTES_FILE ]]; then
  [[ -r $NOTES_FILE ]] || die "cannot read notes file $NOTES_FILE (write it first: a few Markdown bullet points)"
  NOTES_FILE=$(readlink -f "$NOTES_FILE")   # absolute, since we cd below
fi

cd "$(dirname "$(readlink -f "$0")")"
TAG="v$VERSION"
NAME="lcars-theme"
ZIP="dist/$NAME-$VERSION.zip"
NOTES_OUT="dist/$NAME-$VERSION-notes.md"

# --- checks -----------------------------------------------------------------
[[ -z $(git status --porcelain --untracked-files=no) ]] \
  || die "uncommitted changes to tracked files; commit or stash first"
git rev-parse -q --verify "refs/tags/$TAG" >/dev/null && die "tag $TAG already exists"
PREV_TAG=$(git describe --tags --abbrev=0 2>/dev/null || true)
PREV_VERSION=${PREV_TAG#v}
if [[ $PUBLISH == 1 ]]; then
  command -v gh >/dev/null || die "--publish needs the GitHub CLI (gh)"
  gh auth status >/dev/null 2>&1 || die "gh is not logged in; run: gh auth login"
  [[ $(git branch --show-current) == main ]] || die "publish from the main branch"
  git fetch -q origin main
  [[ $(git rev-parse HEAD) == $(git rev-parse origin/main) ]] \
    || die "main and origin/main differ; pull or push first"
fi

# --- bump the version shown in the README's zip install steps ---------------
if [[ -n $PREV_VERSION && $PREV_VERSION != "$VERSION" ]] \
   && grep -q "$NAME-$PREV_VERSION" README.md; then
  sed -i "s/$NAME-${PREV_VERSION//./\\.}\b/$NAME-$VERSION/g" README.md
  info "README: $NAME-$PREV_VERSION -> $NAME-$VERSION"
  git --no-pager diff --stat README.md
  if [[ $PUBLISH == 1 ]]; then
    git commit -q -m "Release $TAG" README.md
  fi
fi

# --- build the zip ------------------------------------------------------------
mkdir -p dist
rm -f "$ZIP"
if [[ $PUBLISH == 1 || -z $(git status --porcelain README.md) ]]; then
  git archive --format=zip --prefix="$NAME/" -o "$ZIP" HEAD
else
  # Dry run with an uncommitted README bump: archive the tree as it would be committed.
  TREE=$(git stash create)            # commit object of the working tree, without touching it
  git archive --format=zip --prefix="$NAME/" -o "$ZIP" "$TREE"
  git checkout -q -- README.md       # undo the bump; --publish redoes it for real
fi

# --- verify the zip ----------------------------------------------------------
listing=$(zipinfo "$ZIP")
tops=$(zipinfo -1 "$ZIP" | cut -d/ -f1 | sort -u)
[[ $tops == "$NAME" ]] || die "zip should have one top folder '$NAME', found: $tops"
for f in install.sh uninstall.sh $(git ls-files bin); do
  grep -qE "^-rwx.* $NAME/$f\$" <<<"$listing" || die "$f is missing or not executable in the zip"
done
grep -q " $NAME/make-release.sh$" <<<"$listing" && die "make-release.sh should not be in the zip"
info "built $ZIP ($(du -h "$ZIP" | cut -f1), $(zipinfo -1 "$ZIP" | grep -vc '/$') files)"

# --- release notes -----------------------------------------------------------
{
  if [[ -n $PREV_TAG ]]; then echo "## Changes since $PREV_TAG"; else echo "## Changes"; fi
  echo
  if [[ -n $NOTES_FILE ]]; then
    cat "$NOTES_FILE"
  elif [[ -n $PREV_TAG ]]; then
    git log --reverse --format='- %s' "$PREV_TAG..HEAD" | grep -v "^- Release $TAG\$" || true
  fi
  cat <<EOF

## Install

Download \`$NAME-$VERSION.zip\` below, then:

\`\`\`bash
cd ~/Downloads
unzip $NAME-$VERSION.zip
cd $NAME
./install.sh
\`\`\`

Log out and back in once, then press **Super+R**. Requires Ubuntu 26.04 with GNOME. Remove with \`./uninstall.sh\`.
EOF
} >"$NOTES_OUT"
info "wrote $NOTES_OUT"

if [[ $PUBLISH == 0 ]]; then
  echo
  echo "Dry run: nothing was committed, tagged or pushed. Check the zip and the notes, then run:"
  echo "  $0 $VERSION${NOTES_FILE:+ --notes $NOTES_FILE} --publish"
  exit 0
fi

# --- publish -----------------------------------------------------------------
git tag -a "$TAG" -m "LCARS desktop theme $TAG"
git push -q origin main "$TAG"
gh release create "$TAG" "$ZIP" --title "LCARS desktop theme $TAG" --notes-file "$NOTES_OUT"
info "published $TAG"
echo
echo "Now update gnome-look.org by hand: Edit product -> Files -> upload $ZIP,"
echo "set the version to $VERSION, and paste the changes from $NOTES_OUT."

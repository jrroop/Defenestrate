#!/bin/bash
set -e
brew install jq
rm -rf ./build
cp -r assets build/
touch build/.ready
which jq
cat <<EOF > build/config.json
{"ok": true}
EOF
ln -s ../shared build/shared

#!/usr/bin/env bash
# 把團隊複製到另一個事業體的資料夾。
# 用法：bash team/new-business.sh <目標資料夾> "<事業名稱>"
set -euo pipefail
src="$(cd "$(dirname "$0")/.." && pwd)"
dst="${1:?用法：bash team/new-business.sh <目標資料夾> \"<事業名稱>\"}"
name="${2:?請給事業名稱}"

mkdir -p "$dst/team/marketing" "$dst/team" "$dst/.claude/agents" "$dst/.claude/skills/team"
if [ -e "$dst/team/business.md" ]; then
  echo "停止：$dst/team/business.md 已經存在，不覆蓋。" >&2
  exit 1
fi

cp "$src"/.claude/agents/team-*.md "$dst/.claude/agents/"
cp "$src/.claude/skills/team/SKILL.md" "$dst/.claude/skills/team/"
cp "$src/team/README.md" "$src/team/business.template.md" "$src/team/new-business.sh" "$dst/team/"
cp "$src/team/marketing/_FORMAT.md" "$dst/team/marketing/"
sed "1s/.*/# 事業設定檔：$name/" "$src/team/business.template.md" > "$dst/team/business.md"
printf '# 待辦清單\n\n%s 建立。先把 team/business.md 填完，再跑一次 /team 晨會，把找到的事記在這裡。\n' "$(date +%F)" > "$dst/team/backlog.md"

echo "完成：團隊已複製到 $dst"
echo "下一步：在 $dst 開 Claude Code，說「幫我填 team/business.md」。"

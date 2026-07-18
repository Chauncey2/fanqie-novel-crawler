# Fanqie Novel Crawler

独立运行的番茄小说书库元信息爬虫。

## 功能

- 抓取书库列表页中的作品详情链接。
- 进入作品详情页提取可信字段，避免列表页字体混淆导致的标题乱码。
- 输出字段：`book_id`、书名、作者、简介、字数、标签、状态、链接、封面图、作者头像、作者简介、最近更新章节、最近更新时间、章节数、来源页码、页内排名、排序方式、抓取时间、详情状态。
- 不抓章节正文。
- 支持页码范围、请求间隔、失败重试、CSV 输出、断点续传。

## 安装

```bash
cd /Users/gaochangju/Documents/projects/fanqie-novel-crawler
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

## 运行

```bash
python -m fanqie_crawler --start-page 1 --end-page 3 --output data/books.csv
```

默认会从已有 `data/books.csv` 续跑：已存在的 `book_id` 会跳过，新抓到的记录会逐本追加写入 CSV。程序中断后，直接用相同命令重跑即可继续。

也可以安装为命令：

```bash
pip install -e .
fanqie-crawler --start-page 1 --end-page 3 --output data/books.csv
```

调试时可以先抓 1 页：

```bash
python -m fanqie_crawler --start-page 1 --end-page 1 --output data/books.csv --delay 0.5
```

如果抓到第 4、5 页后开始频繁 timeout，优先使用保守模式：

```bash
python -m fanqie_crawler \
  --start-page 1 \
  --end-page 100 \
  --output data/books.csv \
  --delay 4 \
  --retries 5 \
  --detail-timeout 60000 \
  --selector-timeout 30000 \
  --cooldown-every-pages 3 \
  --cooldown-seconds 90 \
  --failure-cooldown-seconds 30
```

## 参数

- `--start-page`：起始页，默认 `1`。
- `--end-page`：结束页，默认 `1`。
- `--sort`：列表排序参数，默认 `hottes`，对应原始链接中的 `sort=hottes`。
- `--output`：CSV 输出路径，默认 `data/books.csv`。
- `--delay`：每个页面动作后的等待秒数，默认 `1.5`。
- `--retries`：详情页失败重试次数，默认 `2`。
- `--detail-timeout`：详情页导航超时时间，单位毫秒，默认 `30000`。
- `--selector-timeout`：详情页关键元素等待超时时间，单位毫秒，默认 `15000`。
- `--cooldown-every-pages`：每完成多少个列表页后冷却一次，默认 `0` 表示关闭。
- `--cooldown-seconds`：页间冷却秒数。
- `--failure-cooldown-seconds`：详情页单次失败后的冷却秒数。
- `--headless` / `--no-headless`：是否无头运行浏览器，默认无头。
- `--resume`：从已有 CSV 续跑，默认开启。
- `--no-resume`：覆盖输出文件并从头抓取。

## 合规边界

该脚本只采集公开页面中的作品元信息，不抓取正文，不绕过登录、验证码、付费或风控限制。大批量采集时请调大 `--delay`。

## 数据质量说明

番茄小说书库列表页存在字体/字符混淆，列表页文本可能显示为私有区字符。当前脚本只把列表页作为详情链接来源，书名、作者、简介、字数、标签、状态等字段均从详情页 DOM 提取。

断点续传默认只跳过 `详情状态=ok` 的记录。失败记录不会被永久跳过，重跑时会再次尝试。

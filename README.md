# Fanqie Novel Crawler

独立运行的番茄小说书库元信息爬虫。

## 功能

- 抓取书库列表页。
- 进入作品详情页补充作品简介。
- 输出字段：书名、作者、简介、字数、标签、状态、链接。
- 不抓章节正文。
- 支持页码范围、请求间隔、失败重试、CSV 输出。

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

也可以安装为命令：

```bash
pip install -e .
fanqie-crawler --start-page 1 --end-page 3 --output data/books.csv
```

## 参数

- `--start-page`：起始页，默认 `1`。
- `--end-page`：结束页，默认 `1`。
- `--sort`：列表排序参数，默认 `hottes`，对应原始链接中的 `sort=hottes`。
- `--output`：CSV 输出路径，默认 `data/books.csv`。
- `--delay`：每个页面动作后的等待秒数，默认 `1.5`。
- `--retries`：详情页失败重试次数，默认 `2`。
- `--headless` / `--no-headless`：是否无头运行浏览器，默认无头。

## 合规边界

该脚本只采集公开页面中的作品元信息，不抓取正文，不绕过登录、验证码、付费或风控限制。大批量采集时请调大 `--delay`。


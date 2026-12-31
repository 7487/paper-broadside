# 新主张 · https://proceedings.mlr.press/v267/ng25b.html

## 一句话标题

MUFFIN 附录 G 的带宽数值按 9 位索引复算对应千比特每秒

## 一分钟读懂

传输一秒压缩语音需要多少数据？论文默认设置每秒发 300 个编号，每个占 9 个比特。相乘得 2700 比特，也就是 337.5 字节。表头写的是千字节每秒，数值却和千比特每秒吻合。按表头估算，三档索引的数据量都会大 8 倍。这里只算编号本身，没测音质或文件大小。

## 原说法

ICML 2025 正式版第 5 页说所有量化器用 9 位索引。第 6 页和第 20 页附录 G 将三档带宽写成 2.7、1.35、0.9 kB/s。表中每秒索引数依次为 300、150、100。

## 动手核对

从附录 G 选一行，把每秒索引数乘 9，得到比特每秒。先除以 1000，把结果和表中数值比较。再按 8 比特等于 1 字节换算成千字节每秒，看看哪一步与表头相符。

## 核对结果

按 9 位定长索引复算，三档是 2.7、1.35、0.9 kbit/s，换成 kB/s 分别为 0.3375、0.16875、0.1125。每行的印刷值都是相应千字节数的 8 倍。

## 证据边界

可能只是单位大小写误写。若计入文件头、对齐或实际用不同位宽，要看码流和配置才能算真实大小。复算只约束定长索引，没有推翻听感结果。

## 来源定位

https://proceedings.mlr.press/v267/ng25b.html ICML 2025，PMLR 267，论文第 5 页训练设置、第 6 页传输速率、第 20 页附录 G 的 Bandwidth 和 Token/s 列。

## 调查记录

### 索引占多少位

[正式 PDF 第 5 页](https://raw.githubusercontent.com/mlresearch/v267/main/assets/ng25b/ng25b.pdf#page=5)写的是 “9-bit code lookup”。附录 G 的三个 MUFFIN 行分别列出 75、25、12.5 Hz。直接使用每行整套编码器的 Token/s，不再乘码本数。用十进制千位，净码率为每秒索引数乘 9 再除以 1000，单位为 kbit/s。若保留数值，建议把对应单位改为 kbit/s。

[公开计算函数](https://github.com/dianwen-ng/MUFFIN/blob/f6b9c8ac4bd77e1a2043ecb5db3d586974caf01a/muffin/modules/specEMAQuantize.py#L81-L104)用 log2(bins) 乘帧率得到单个量化器每秒的比特数。[75 Hz 配置](https://github.com/dianwen-ng/MUFFIN/blob/f6b9c8ac4bd77e1a2043ecb5db3d586974caf01a/egs/configs/config_24k_512codes_75hz.json)有 4 层、512 个码字。75 × 4 × 9 = 2700 bit/s，和表中第一行相符。

### 哪些条件会改变复算

同一版本的 [12.5 Hz 示例](https://github.com/dianwen-ng/MUFFIN/blob/f6b9c8ac4bd77e1a2043ecb5db3d586974caf01a/egs/configs/config_24k_1024codes_12hz.json)有 8 层、1024 个码字。若每秒 100 个索引各用 10 位，得到 1 kbit/s。不能据此认定示例就是论文第三行的训练配置。

核对了[预印本](https://arxiv.org/abs/2505.07235)、正式版和项目公开讨论，未见解释此单位的勘误。若表中统计另有封装或编码，请提供各行实际配置、打包规则及字节计数。没有重训模型、生成码流或复测听感。

### 复核与披露

所核正式版 PDF 的 SHA-256 为 `d60758617ce1afd734227bc7612d7ac75d7d62fd2ed0d0357d42776d160899e1`。在本目录执行 `python3 -I evidence/check.py`。[复算脚本](evidence/check.py)只用 Python 3 标准库，输入为从上述页码转录的数值。先逐项比对原表和脚本输入。脚本不下载材料，也不自动识别表格。

证据等级建议 E2。论文各版本和项目代码来自同一团队。脚本沿用论文数据，不能算独立实验。OpenAI Codex（GPT-6）辅助检索、核对原文、编写脚本、复算、起草和测试证据卡。投稿人无相关利益关系。原创代码和文档按 MITNC-1.0（No Claude）授权，原创复算数据按 CC BY 4.0 授权。第三方材料权利归原权利人，仅链接原件并引用复核所需的事实。

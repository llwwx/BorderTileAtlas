<div align="center">

<img src="assets/banner.zh-CN.svg" alt="BorderTileAtlas · 右下切片舍弃左列、上行和下方填充" width="100%">

**规划重叠的栅格推理窗口，逐窗检查每块预测应回填哪些像元。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

推理时可以保留重叠上下文，拼接时每个像元只写**一次**。在[离线拼接图](demo/index.html)上选择切片，对照局部裁剪和回填矩形。

[查看英文桌面截图](assets/browser.png)

## 一分钟上手 · 让拼接缝远离瓦片边缘

用 6 × 5 的模型窗口按 4 × 3 的步长滑动。设置 `"ownership_mode":"center"` 后，右下角瓦片在左边和上边各裁去一个像元。也可打开[离线演示](demo/index.html) 点击 **Center seams**。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python bordertileatlas.py examples/center_seams.json --json
```

[完整输入](examples/center_seams.json) · [完整报告](examples/center_seams.report.json) · 退出码 `0` · `details.windows[3]`

```json
{
  "window": [
    4,
    3,
    6,
    5
  ],
  "valid": [
    6,
    4
  ],
  "pad_right_bottom": [
    0,
    1
  ],
  "ownership": [
    5,
    4,
    5,
    3
  ],
  "local_crop": [
    1,
    1,
    5,
    3
  ]
}
```

按 `local_crop` 从瓦片读取，按 `ownership` 写入拼接图。两者均采用从 0 开始的 `[x,y,宽,高]`。每条内部边界向重叠区内移动 `floor((窗口尺寸 − 步长) / 2)`，奇数多出的一格归后一个瓦片。外边缘只保留原图中的有效像元。默认 `stride` 保留原方案。工具不做融合或重采样。

<img src="assets/demo.zh-CN.svg" alt="center_seams.json 的终端结果及退出码 0" width="100%">

## 为什么用 BorderTileAtlas

- 相邻窗口重复写入。
- 边界像元缺失。
- 填充区域占比过高。

<img src="assets/concept.zh-CN.svg" alt="右下切片舍弃左列、上行和下方填充" width="100%">

在右下切片中从 `[1,1]` 开始读，取出 **5 × 3** 个像元，写到整图的 `[5,4]`。网页切换到步长模式后可以看到接缝位置变化。

## 快速开始

下载仓库后，在浏览器中打开 [demo/index.html](demo/index.html)，可选择内置样例或直接修改输入。

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python bordertileatlas.py examples/clean.json
python -m pip install .
bordertileatlas examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
bordertileatlas examples/flagged.json
```

## 工作原理

按步长规划重叠读取窗口与互斥写入区域。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_pad_fraction"] = 0
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "tiles": 6,
  "owned_pixels": 63,
  "padded_pixels": 8,
  "pad_fraction": 0.08333333333333333
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
bordertileatlas examples/clean.json --json > report.json
```

## 输入与输出

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `width` | `9` | `2` |
| `height` | `7` | `3` |
| `tile_width` | `4` | `8` |
| `tile_height` | `4` | `8` |
| `stride_x` | `3` | `4` |
| `stride_y` | `3` | `4` |
| `max_pad_fraction` | `0.2` | `0.2` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `tiles` | `6` | `1` |
| `owned_pixels` | `63` | `6` |
| `padded_pixels` | `8` | `58` |
| `pad_fraction` | `0.08333333333333333` | `0.90625` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
bordertileatlas [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

具体假设和边界条件见下方使用详解。

## 使用详解

### 为大幅影像规划不漏写、不重复写的切片推理

大幅遥感栅格常无法整除模型输入尺寸。重叠切片提供上下文，但容易导致重复写入、边缘空洞或填充像素混入输出。BorderTileAtlas 分离推理窗口与唯一输出归属矩形，并明确计算填充预算。

| 功能 | 输出 |
|---|---|
| 切片网格 | 规则步长的请求窗口 |
| 边界处理 | 有效读取尺寸与右侧/底部填充量 |
| 唯一归属 | 不重叠且完整覆盖原始像素的输出矩形 |
| 填充预算 | 填充像素数及占推理输入总像素比例 |
| 工程集成 | JSON 规划文件与无需栅格 I/O 的 Python API |

### 快速开始

### 交互浏览器

[下载源码 ZIP](https://github.com/llwwx/BorderTileAtlas/archive/refs/heads/main.zip) 并解压，用现代浏览器打开其中的 `demo/index.html`（GitHub 文件预览仅展示代码）。编辑输入，点击 **Analyze**，使用 **Download JSON** 下载完整规划。

### Python CLI

Python 3.11+，仅依赖标准库。在解压后的仓库目录执行：

```bash
python bordertileatlas.py examples/clean.json
python bordertileatlas.py examples/flagged.json --json
```

若已具备构建工具，也可安装本地源码：

```bash
python -m pip install .
bordertileatlas examples/clean.json --json
```

运行源码或现成 HTML 无需联网、GPU、栅格处理库或 API 密钥。

### 可复现实例

[干净样例](examples/clean.json)：9 × 7 影像，4 × 4 推理窗口，水平与垂直步长均为 3。

```json
{
  "width": 9,
  "height": 7,
  "tile_width": 4,
  "tile_height": 4,
  "stride_x": 3,
  "stride_y": 3,
  "max_pad_fraction": 0.2
}
```

| 样例 | 切片数 | 归属像素 | 填充像素 | 填充比例 | 退出码 |
|---|---:|---:|---:|---:|---:|
| [9 × 7 影像](examples/clean.report.json) | 6 | 63 | 8 | 8.33% | 0 |
| [2 × 3 影像，8 × 8 切片](examples/flagged.report.json) | 1 | 6 | 58 | 90.63% | 1 |

表中数值为合成样例实际输出。干净样例的 3 × 2 窗口网格共包含 96 个推理输入像素（含重叠与填充），归属像素 63 恰为原始 9 × 7 影像覆盖范围。

### 输入与输出：区分窗口和归属矩形

尺寸和步长为 1 至 10,000,000 的整数。步长不能超过对应窗口尺寸。`max_pad_fraction` 是 0 至 1 的阈值。最多接受 100,000 个窗口。

`details.windows` 中每项包含：

| 字段 | 值 | 含义 |
|---|---|---|
| `window` | [x, y, tw, th] | 请求的推理窗口，全局坐标 |
| `valid` | [vw, vh] | 实际可读取的有效尺寸 |
| `pad_right_bottom` | [tw−vw, th−vh] | 补齐模型输入的右侧、底部填充 |
| `ownership` | [x, y, ow, oh] | 唯一全局输出归属矩形 |
| `local_crop` | [left, top, ow, oh] | 从预测瓦片读取的局部矩形，仅 `center` 模式提供 |

例如第一行最后一个窗口从 x=6、y=0 开始，请求 4 × 4 输入，实际读取 3 × 4，右侧填充一列，最终仅归属 3 × 3 像素。本例采用默认的 `stride` 模式。切换到 `center` 后，内部接缝移入重叠区，最后一行与列仍延伸到原图边界。

### 将预测写入全局影像恰好一次

读取有效区域、填充至指定大小后推理。对 `details.windows` 中的每条 `entry`，分别取全局目标和对应的局部裁剪框。下面假设预测数组的空间维在前。只有默认模式始终从瓦片左上角开始读取。

```python
x, y, ow, oh = entry["ownership"]
left, top, _, _ = entry.get("local_crop", [0, 0, ow, oh])
output[y : y + oh, x : x + ow] = tile_prediction[top : top + oh, left : left + ow]
```

尾部通道维保持不变，填充像素不会被写入。重叠上下文是否改善模型预测属于另一问题，与此处确定性归属规则无关。

`--json` 返回 `schema_version`、`ok`、`summary`、`details`，含所有窗口与网格尺寸。退出码 **0** 表示填充比例不超阈值，**1** 表示超阈值，**2** 表示输入有误。

### Python API

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["windows"][-1])
```

### 适用边界

网格从左上角起始，仅右侧/底部填充。不读取影像、不执行地理配准重采样、不指定填充像素值、不进行加权融合。工具生成精确的输出归属规划，而非模型预测质量保证。

当推理输入的像素总数超出 JavaScript 安全整数范围时，浏览器会拒绝计算，此时用 Python CLI 获得精确大整数计数。大规划的可视化会省略绘制全部矩形，但完整下载 JSON 仍包含所有接受的窗口。

### 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

测试覆盖原始像素唯一归属、不同窗口与步长的实际裁剪重建、填充计数及精确大整数。[持续集成](.github/workflows/ci.yml) 在 Linux、Windows、macOS 上构建 wheel 并验证安装后的命令行。可选 Chromium 浏览器与下载测试见 [tools/check_browser.py](tools/check_browser.py)，需 Playwright/Chromium。

[问题反馈](https://github.com/llwwx/BorderTileAtlas/issues) · [贡献指南](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [0BSD 许可证](LICENSE)

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)

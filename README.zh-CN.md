<div align="center">

<h1>BorderTileAtlas</h1>

<p><strong>遥感栅格切片归属与边界填充规划</strong></p>

<p>精确影像覆盖 · 明确填充预算 · 可复现切片计划</p>

<p>
  <a href="https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml"><img src="https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-0BSD-475569?style=flat-square" alt="0BSD license"></a>
  <img src="https://img.shields.io/badge/offline-local%20first-0D9488?style=flat-square" alt="Offline, local first">
</p>

<p><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="https://github.com/llwwx/BorderTileAtlas/archive/refs/heads/main.zip">下载源码 ZIP</a> · <a href="examples/">样例数据</a> · <a href="tests/">测试</a></p>



<img src="assets/browser.png" alt="本地浏览器展示唯一归属裁剪与填充窗口" width="900">
</div>

## 为大幅影像规划不漏写、不重复写的切片推理

大幅遥感栅格常无法整除模型输入尺寸。重叠切片提供上下文，但容易导致重复写入、边缘空洞或填充像素混入输出。BorderTileAtlas 分离推理窗口与唯一输出归属矩形，并明确计算填充预算。

| 功能 | 输出 |
|---|---|
| 切片网格 | 规则步长的请求窗口 |
| 边界处理 | 有效读取尺寸与右侧/底部填充量 |
| 唯一归属 | 不重叠且完整覆盖原始像素的输出矩形 |
| 填充预算 | 填充像素数及占推理输入总像素比例 |
| 工程集成 | JSON 规划文件与无需栅格 I/O 的 Python API |

## 快速开始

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

## 可复现实例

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

<img src="assets/demo.svg" alt="合成样例的实际计算结果" width="760">

表中数值为合成样例实际输出。干净样例的 3 × 2 窗口网格共包含 96 个推理输入像素（含重叠与填充），归属像素 63 恰为原始 9 × 7 影像覆盖范围。

## 输入与输出：区分窗口和归属矩形

尺寸和步长为 1 至 10,000,000 的整数。步长不能超过对应窗口尺寸。`max_pad_fraction` 是 0 至 1 的阈值。最多接受 100,000 个窗口。

`details.windows` 中每项包含：

| 字段 | 值 | 含义 |
|---|---|---|
| `window` | [x, y, tw, th] | 请求的推理窗口，全局坐标 |
| `valid` | [vw, vh] | 实际可读取的有效尺寸 |
| `pad_right_bottom` | [tw−vw, th−vh] | 补齐模型输入的右侧、底部填充 |
| `ownership` | [x, y, ow, oh] | 唯一全局输出归属矩形 |

例如第一行最后一个窗口从 x=6、y=0 开始，请求 4 × 4 输入，实际读取 3 × 4，右侧填充一列，最终仅归属 3 × 3 像素。全部输出按左上角步长网格定义归属，最后一行与列延伸到原图边界。

### 将预测写入全局影像恰好一次

读取有效区域、填充至指定大小后推理。若预测数组的空间维度在前（如 NumPy 图像数组），则将局部左上角裁剪写入独立的全局归属区域：

```python
output[y : y + oh, x : x + ow] = tile_prediction[:oh, :ow]
```

尾部通道维保持不变，填充像素不会被写入。重叠上下文是否改善模型预测属于另一问题，与此处确定性归属规则无关。

`--json` 返回 `schema_version`、`ok`、`summary`、`details`，含所有窗口与网格尺寸。退出码 **0** 表示填充比例不超阈值，**1** 表示超阈值，**2** 表示输入有误。

## Python API

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["windows"][-1])
```

## 适用边界

网格从左上角起始，仅右侧/底部填充。不读取影像、不执行地理配准重采样、不指定填充像素值、不进行加权融合。工具生成精确的输出归属规划，而非模型预测质量保证。

当推理输入的像素总数超出 JavaScript 安全整数范围时，浏览器会拒绝计算，此时用 Python CLI 获得精确大整数计数。大规划的可视化会省略绘制全部矩形，但完整下载 JSON 仍包含所有接受的窗口。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

测试覆盖原始像素唯一归属、不同窗口与步长的实际裁剪重建、填充计数及精确大整数。[持续集成](.github/workflows/ci.yml) 在 Linux、Windows、macOS 上构建 wheel 并验证安装后的命令行。可选 Chromium 浏览器与下载测试见 [tools/check_browser.py](tools/check_browser.py)，需 Playwright/Chromium。

[问题反馈](https://github.com/llwwx/BorderTileAtlas/issues) · [贡献指南](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [0BSD 许可证](LICENSE)

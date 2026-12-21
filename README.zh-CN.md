# BorderTileAtlas · 栅格切片填充与覆盖规划

![真实合成样例结果](assets/demo.svg)

Python 3.11+，纯标准库，无需 GPU 或 API 密钥。本地运行：

```bash
python -m pip install .
bordertileatlas examples/clean.json
bordertileatlas examples/flagged.json --json
```

输出 JSON 中的 summary 是摘要、details 是具体结果；退出码 0 为通过、1 为发现问题、2 为输入有误。示例和实际结果均在 examples/。
输入字段和方法边界见 [英文完整 README](README.md)。测试命令：`python -m unittest discover -s tests -v`。

所有尺寸与步长为 1 至 10,000,000 的整数。归属裁剪采用从左上角开始的步长网格；最后一行/列延伸到图像边界，重叠区并非分配给最早覆盖它的窗口。每个 ownership=[x,y,ow,oh] 对应局部预测的左上角 [:oh,:ow]，将其写入全局输出 [y:y+oh,x:x+ow] 即可，无需重叠加权且不写入填充区。浏览器可下载完整 JSON；像素总数超出 JavaScript 安全整数时请使用精确计算的 Python CLI。

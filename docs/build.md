# 从本机原版 EL 构建

构建仅使用 retoc 的 UE4_26 路径，无需旧 Mod、资产模板、UE 工程或编辑器。运行时和构建时的依赖不同，玩家只需安装 Release 的 ZIP。

## 验证环境

| 依赖 | 实测版本 | 用途 |
|---|---|---|
| EL Steam Windows | App 1369630，Build 8834157 | 原版 Texture2D 和 SpineAtlasAsset |
| [retoc](https://github.com/trumank/retoc/releases/tag/v0.1.5) | 0.1.5，Windows x64 | 读取原版 IoStore，写入并回读补丁 |
| [waifu2x-ncnn-vulkan](https://github.com/nihui/waifu2x-ncnn-vulkan/releases/tag/20250915) | 20250915 Windows，models-cunet | GPU 放大 RGB，保留模型目录和随附运行库 |
| [FFmpeg](https://ffmpeg.org/download.html) | N-120856-g9893d66add-20250831 | DDS 解码、Alpha 双三次插值与通道合并 |
| [DirectXTex texconv](https://github.com/microsoft/DirectXTex/releases/tag/dec2026) | dec2026 Windows x64 | BC3 单 mip 编码 |
| Python、Pillow、NumPy | 3.14.11、13.0.0、2.5.5 | 编排、二进制读写和离线质量测量 |

验证机使用 RTX 3070 Laptop GPU，驱动 610.62。需要 Vulkan。Pillow 和 NumPy 版本见 [requirements.txt](../requirements.txt)。工具及模型文件摘要见 [tools.json](../data/tools.json)。

## PowerShell 构建

将各工具解压到自己的目录，保留 waifu2x 的 models-cunet 子目录。以下示例从仓库根目录运行。把可执行文件路径替换为本机值，FFmpeg 默认从 PATH 查找，也可用 `--ffmpeg` 指定。

```powershell
python -m pip install -r requirements.txt
$paks = 'C:\Game\Steam\steamapps\common\ENDER LILIES\EnderLilies\Content\Paks'
python tools/build.py --paks $paks --retoc C:\Tools\retoc\retoc.exe --waifu C:\Tools\waifu2x\waifu2x-ncnn-vulkan.exe --texconv C:\Tools\DirectXTex\texconv.exe --job work/build-01
```

每次指定新的工作目录。成功时最后一行输出 ZIP 路径和 SHA-256。产物位于 `work/build-01/LilyRuntime-SpineHD-2x.zip`，逐页回读结果位于同目录的 `verification.json`。确认结果并完成[实机验收](validation.md)后，再将 ZIP 上传至对应版本的 Release。

## 构建如何做出判断

1. 校验 global 和 EnderLilies-WindowsNoEditor 的 .utoc、.ucas 四个文件，只将这四个原版输入复制到工作目录。原有补丁和其他 Mods 不参与构建。
2. 从 [34 页清单](../data/pages.json) 的 33 个图集取回 atlasPages 引用，解析导入对象和 rawData 的页名、顺序、size。支持本文涉及的窄字符串和 UTF-16LE 字符串。再从 34 个原版 Texture2D 核对 ImportedSize、实际 mip 和像素格式。
3. 实际宽高都是 atlas 的一半时才处理。宽高都相等则保留。ImportedSize 在半尺寸贴图中也可能已等于 atlas，不能单独作为判据。任何其他比例、路径或序列化布局变化均终止构建。
4. 保留整页透明边距和相对坐标。RGB 用 CUnet 的 `-s 2 -n -1 -t 256`，关闭降噪。原 Alpha 单独用双三次滤波放大后与 RGB 合并。texconv 使用 `-f BC3_UNORM -m 1 -dx9`。保留原版 UV，模型和动作的位置不变。
5. 在这 28 份原版对象的工作副本中更新内联 mip、平台尺寸、长度及偏移。retoc 以 `to-zen --version UE4_26 --no-parallel` 生成新容器和配套 .pak。ZIP 使用固定顺序和时间戳。
6. 解开 ZIP 核对三个成员及其哈希，运行 retoc verify，再独立挂载补丁和原版 global。全量 to-legacy 回读，核对恰好 28 对资源、目标尺寸、单 mip、PF_DXT5 和每页 BC3 载荷，然后统计图像误差。

解析偏移依据本次锁定的游戏及 retoc 版本。其他游戏版本、更改过的 mip 布局、非内联资源或增加角色都需要重新核对序列化结构。不同驱动、编码器或压缩库可能产生不同字节。

# LilyRuntime-SpineHD

《终焉之莉莉》角色 Spine 贴图高清补丁。针对 LilyRuntime 使用的六套莉莉外观和可装备英灵，将 28 页低分辨率贴图的宽高各放大 2 倍，达到原版 Spine atlas 声明的尺寸。只覆盖 Texture2D，保留原版图集布局、骨骼、动画、材质和角色逻辑。

**[下载 v1.0.0 · 15.2 MiB](https://github.com/f14XuanLv/LilyRuntime-SpineHD/releases/download/v1.0.0/LilyRuntime-SpineHD-2x.zip)**　·　[发行说明与 SHA-256](https://github.com/f14XuanLv/LilyRuntime-SpineHD/releases/tag/v1.0.0)　·　[34 页完整对照](docs/pages.md)

## 安装

已在 Steam Windows 版 ENDER LILIES，App 1369630，Build 8834157 验证。运行补丁无需 UE 编辑器、Python、UE4SS 或额外脚本。

1. 关闭后台 EL。找到 LilyRuntime 实际启动的那份游戏。多个宿主共用同一后台实例时，只需安装一次。
2. 如该实例已有 `LilyJourneys_SpineHD_0_P` 或 `LilyHD_p0001_0_P`，先移出旧包的三个同名文件，避免重复覆盖。由 LilyJourneys 自动部署的实例需先停用旧包自动部署，避免下次启动时恢复。
3. 把 **LilyRuntime-SpineHD-2x.zip** 解压到该实例的 `EnderLilies/Content/Paks/`。ZIP 已含 `~mods`，不要再套一层目录。GitHub 自动生成的 Source code 压缩包只含仓库内容。

安装完成后应有以下三个文件。卸载时关闭游戏，仅移出这三个文件。

```text
EnderLilies/Content/Paks/~mods/
├── LilyRuntime_SpineHD_0_P.pak
├── LilyRuntime_SpineHD_0_P.ucas
└── LilyRuntime_SpineHD_0_P.utoc
```

## 哪些贴图会出现在旅行画面里

EL 在源端绘制莉莉、召唤物、随从和关联技能，宿主接收渲染后的共享画面。下表按 EL 网格材质实际绑定的 `SpriteTexture` 去重。同一个英灵出招与休息时共用贴图。此范围不含场景 NPC、普通敌人、粒子和 HUD。

| 来源 | 相关页数 | waifu2x 2× | 沿用原版 |
|---|---:|---:|---:|
| 莉莉 p0001 至 p0006 | 6 | 6 | 0 |
| 26 个英灵，含 s2112 的第二页 | 27 | 22 | 5 |
| s5020 奥义的独立 s5021 | 1 | 0 | 1 |
| **合计** | **34** | **28** | **6** |

`s2012_slime`、`s2102_Crow`、`s2192_Gargoyle`、`s2232_Dragon`、`s5010_Younger_Sister` 和 `s5021_Old_Sister` 已达到图集尺寸，发行包没有覆盖这六页。

## 复现与验证

- [依赖、构建命令和输入校验](docs/build.md) · [复核提示词](docs/prompts.md)
- [对象路径、蓝图引用和玩家表行号](data/pages.json) · [逐页对照表](docs/pages.md)
- [实机验收方法](docs/validation.md) · [原版与高清实机读数](data/bindings.json) · [ZIP 哈希和图像质量记录](data/verification.json)

构建从本机原版 EL 开始，使用 retoc、waifu2x CUnet 和 BC3 编码器。Git 只保存代码、文档和测量记录，成品通过 Releases 分发。超分辨率会推算细节，无法恢复缺失的美术原稿。本项目为非官方玩家 Mod。

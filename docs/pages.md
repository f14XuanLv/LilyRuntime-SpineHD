# 34 页 Spine 贴图对照

以 Steam Windows 8834157 的 EL 源端材质读数为准。原版列是实际解码的最高 mip，目标列同时与 atlas 页头和装包后的实机读数相符。每行对应一个页引用。仅计入玩家、可装备英灵、随从及关联奥义使用的 Spine 页。完整包路径、atlas、玩家表行号、蓝图和处理动作见 [pages.json](../data/pages.json)。

| Character 目录 | Texture2D 对象 | 页 | 原版 | 目标 | 处理 |
|---|---|---:|---:|---:|---|
| `p0001_Lily` | `p0001_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `p0002_Lily` | `p0002_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `p0003_Lily` | `p0003_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `p0004_Lily` | `p0004_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `p0005_Lily` | `p0005_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `p0006_Lily` | `p0006_Lily` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `s2002_Knight` | `s2002_Knight` | 1 | 1024×512 | 2048×1024 | waifu2x 2× |
| `s2012_Slime` | `s2012_slime` | 1 | 1024×1024 | 1024×1024 | **保留** |
| `s2022_Soldier` | `s2022_Soldier` | 1 | 1024×512 | 2048×1024 | waifu2x 2× |
| `s2032_BigKnight` | `s2032_Big_Knight` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2052_Toad` | `s2052_Toad` | 1 | 1024×256 | 2048×512 | waifu2x 2× |
| `s2072_Mimic` | `s2072_Mimic` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2082_Dog` | `s2082_Dog` | 1 | 256×1024 | 512×2048 | waifu2x 2× |
| `s2092_Priest` | `s2092_Priest` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2102_Crow` | `s2102_Crow` | 1 | 1024×1024 | 1024×1024 | **保留** |
| `s2112_Ork` | `s2112_Ork` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2112_Ork` | `s2112_Ork2` | 2 | 128×1024 | 256×2048 | waifu2x 2× |
| `s2122_Fungus` | `s2122_Fungus` | 1 | 512×1024 | 1024×2048 | waifu2x 2× |
| `s2132_Mandrake` | `s2132_Mandrake` | 1 | 256×1024 | 512×2048 | waifu2x 2× |
| `s2162_Spider` | `s2162_Spider` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2172_Inferior` | `s2172_Inferior` | 1 | 1024×512 | 2048×1024 | waifu2x 2× |
| `s2182_Shadow` | `s2182_Shadow` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s2192_Gargoyle` | `s2192_Gargoyle` | 1 | 2048×2048 | 2048×2048 | **保留** |
| `s2232_Dragon` | `s2232_Dragon` | 1 | 1024×2048 | 1024×2048 | **保留** |
| `s5000_Unknown` | `s5000_Unknown` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s5010_YoungerSister` | `s5010_Younger_Sister` | 1 | 2048×1024 | 2048×1024 | **保留** |
| `s5020_OlderSister` | `s5020_Old_Sister` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s5021_OlderSister` | `s5021_Old_Sister` | 1 | 2048×2048 | 2048×2048 | **保留** |
| `s5030_Leader` | `s5030_Leader` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s5040_Witch` | `s5040_Witch` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s5050_Giant` | `s5050_Giant` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |
| `s5060_Assassin` | `s5060_Assassin` | 1 | 1024×512 | 2048×1024 | waifu2x 2× |
| `s5070_Killer` | `s5070_Killer` | 1 | 1024×512 | 2048×1024 | waifu2x 2× |
| `s5080_Alchemist` | `s5080_Alchemist` | 1 | 1024×1024 | 2048×2048 | waifu2x 2× |

注意 `s2112_Ork` 有两页。`s5020` 使用自己的 2× 贴图，奥义另外使用保持原尺寸的 `s5021_Old_Sister`。页名 `s2012_Slime.png` 对应的实际对象名是 `s2012_slime`，生成输入文件名时使用对象名。

源端对照见 [bindings.json](../data/bindings.json)，28 张成品质量记录见 [verification.json](../data/verification.json)。

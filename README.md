# Ayu for OpenIDEA

把 VS Code 的 [ayu](https://github.com/ayu-theme/vscode-ayu) 主题移植到 [OpenIDEA](https://github.com/l0ng-ai/openidea)。

六个主题，和 VS Code 主题选择器里的叫法一致：

| 变体 | 带边框 | 无边框 |
|---|---|---|
| Mirage | Ayu Mirage | Ayu Mirage Unbordered |
| Dark | Ayu Dark | Ayu Dark Unbordered |
| Light | Ayu Light | Ayu Light Unbordered |

VS Code 的设置里写 `"workbench.colorTheme": "Ayu Mirage"` 时，实际生效的是**无边框**版，对应这里的 **Ayu Mirage Unbordered**。

## 安装

任选一种，装完在 **设置 › 外观 › 主题** 里选一个 Ayu 主题：

- **压缩包**：`mi.ayu-0.2.0.zip` → **设置 › 插件 › ⚙ › 从插件包文件安装…**，选中它。
- **源码目录**：克隆本仓库 → **设置 › 插件 › ⚙ › 从磁盘安装插件…**，选中仓库目录。

未签名的包会多一条警告，属正常。

## 和 VS Code 看起来一样

- **括号按层级着色**：VS Code 默认开启，ayu 用的是 VS Code 的默认括号色。在 OpenIDEA 里打开 **设置 › 编辑器 › 彩虹括号** 才一样；不开时括号是 `punctuation.section` 的颜色。
- **语义高亮**（设置 › 编辑器 › 配色方案 › 语义高亮）请保持关闭：ayu 没有彩虹变量色。

## 已知差异

OpenIDEA 的主题比 VS Code 粗，少数地方只能取其一：

- JSON、YAML、CSS 的键与代码里的属性共用一种颜色，取了属性的白；VS Code 里这些键是青色。
- Python 内置函数与 TS 库方法同色（黄）；VS Code + ayu 里 Python 内置函数是鲑色。
- Markdown 的粗体、斜体、删除线样式由 OpenIDEA 写死。
- 模板字符串里的 `${` `}` 在 OpenIDEA 里是注解色，VS Code 里是橙色。

## 重新生成

色值来自 `source/` 里的 VS Code 主题文件，按 `mappings.json` 的对应关系由 `gen.py` 生成 `themes/` 和压缩包：

    python3 -I gen.py

## 许可

配色来自 ayu（MIT，Ike Ku 等），许可见 [LICENSE](LICENSE)。

`source/ayu-*.json` 是 ayu 扩展的原文件；`source/openidea-template.*.json` 取自 [OpenIDEA](https://github.com/l0ng-ai/openidea) 仓库（Apache-2.0），仅作 token 清单参考。

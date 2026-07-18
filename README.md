# FormaGate

FormaGate 是一个面向论文主稿的 Codex skill。它根据导师、学校、会议或期刊要求修改论文格式，保留真实修订痕迹，并通过 DOCX/PDF 渲染检查表格分页、裁切和内容缺失。

## 主要能力

- 支持“仅修改格式”和“完全按要求修改”两种模式
- 从 Word、PDF、网页、文字或图片中提取格式要求
- 保留原稿和真实 Word 修订痕迹
- 将必须由用户填写的姓名、单位、邮箱等信息标为黄色
- 检查字体、段落、标题、页边距、页眉页脚、图表、公式和参考文献
- 对表格进行 DOCX 结构检查、PDF 内容对照和逐页视觉检查
- 最终只交付一个修改后的论文主稿

## 安装

在 Codex 中使用 `$skill-installer`，安装以下 GitHub 目录：

```text
https://github.com/piki176/FormaGate/tree/main/skills/formagate
```

Windows + Microsoft Word 是 DOCX 完整流程的推荐环境；macOS/Linux 为部分支持。
安装后如果 skill 没有立即出现，请重新启动。

## 使用

用户可以直接用自然语言描述任务，例如：

```text
按这份期刊要求修改我的论文格式，保留修订痕迹，并重点检查表格分页是否完整。
```

Codex 会根据任务自动调用该 skill。需要确保调用时，也可以显式使用：

```text
使用 $formagate 按提供的要求修改这篇论文。
```

## 范围

该 skill 只处理论文主稿，包括正文、图表、公式、引文和参考文献。它不处理源码、数据集、补充材料、投稿表单、幻灯片或投稿系统操作。

Skill 源文件位于 [`skills/formagate`](skills/formagate)。

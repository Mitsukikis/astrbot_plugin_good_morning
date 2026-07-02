# astrbot_plugin_good_morning

带随机表情包的群早安晚安记录插件，移植自 [`azmiao/good_morning`](https://github.com/azmiao/good_morning)。

## 安装

把插件目录放到 AstrBot 的 `data/plugins/astrbot_plugin_good_morning`，然后重启 AstrBot。

也可以下载 Release 里的 `astrbot_plugin_good_morning-*.zip`，解压后将里面的 `astrbot_plugin_good_morning` 文件夹放进 `data/plugins`。

## 命令

- `早` / `早安` / `早安喵` / `早上好` / `起床`
- `晚安` / `晚安喵` / `睡觉` / `睡觉觉` / `上床睡觉`
- `我的作息`
- `群友作息`
- `早安晚安帮助`

记录数据保存在 `data/plugin_data/astrbot_plugin_good_morning/records.json`。

插件固定按北京时间（UTC+8）判断“早上、下午、晚上、凌晨”的回复文案。

## 配置

- `send_image`: 是否在回复前发送随机表情包，默认开启。

## 说明

本仓库保留原插件的随机图片和核心文案风格，并适配为 AstrBot 插件 API。

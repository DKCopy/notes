# DKCopy 技术笔记

从 [force_eagle 的 CSDN 博客](https://blog.csdn.net/force_eagle) 迁移的技术选集，按文章原始日期归档。网站提供标题搜索、主题和年份筛选；旧版本配置保留其历史背景。

## 本地预览

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
.venv/bin/python verify.py
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

打开 http://localhost:8000/。构建会重建 `dist/`；不提交构建产物。

## 管理内容

- `catalog.json` 记录公开文章的 ID、日期、标题、主题和原文地址（如有）。CSDN 文章用原数字 ID；个人笔记整理稿用 `note-<slug>`，日期为整理发布日，不填写 CSDN 原文地址。
- `articles/<ID>.md` 保存正文；图片放在 `assets/<ID>/`，Markdown 使用 `../assets/<ID>/文件名`。
- 增删文章时同时调整目录、清单及独用素材。提交前运行构建和校验。
- 此仓库不包含完整 CSDN 存档、抓取记录和未入选条目。公开前确认正文和配图的再发布权利，并核查旧配置、日志和截图中的环境信息。

## 个人笔记发布前核验

- 先对照适用版本的上游文档或源码，再用最小实验验证可运行的关键步骤。不能复现的关键结论先留在本地；参考性说明与实测结果分开标注。
- 稿件写清版本、验证范围、观察结果和未验证项。整理原文时去除私有环境细节，且不把未测试的配置写成已验证。
- 发布前运行构建与链接校验；上线后再检查文章和归档入口。站点构建通过不等于笔记中的技术步骤已经验证。

## GitHub Pages

1. 将本目录的 Git 仓库推送到目标 GitHub 仓库的 `main`，不要上传上级 CSDN 存档。
2. 在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
3. 在 **Actions → GitHub Pages → Run workflow** 触发首次部署；以后推送 `main` 会自动构建和部署。部署环境显示站点地址。

站内链接使用相对路径，同时兼容账号主页和项目站点。参见 [GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。

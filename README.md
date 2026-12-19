# 崇祯四百年谱 · 站

`site/` 这个文件夹就是整个网站，上传的就是它里面的东西。

---

## 第一次上线（约五分钟）

1. GitHub 右上角 **+** → **New repository**。
   名字随意，它会出现在网址里（比如 `sanxing`）；选 **Public**；点 **Create repository**。
2. 在新仓库页面点 **uploading an existing file**。
3. 打开 `site` 文件夹，**全选里面的东西**（不是 site 文件夹本身），拖进网页。等传完，点 **Commit changes**。
4. 仓库顶上 **Settings** → 左栏 **Pages** → Source 选 **Deploy from a branch** → Branch 选 **main**、**/(root)** → **Save**。
5. 等一两分钟再刷新这一页，顶上会出现网址：`https://用户名.github.io/仓库名/`

> 仓库名如果取成 `用户名.github.io`，网址就是 `https://用户名.github.io/`，不带尾巴。

---

## 匿名须知

- **只传 `site` 里的东西。** `src`、`build.py`、这份 README 都留在本机，不上传。
- **用网页拖拽上传最省心**：提交记录只挂在这个 GitHub 账号名下，不带本机信息。
- 若改用 git 命令行：先在仓库文件夹里执行 `git config user.name "笔名"` 和 `git config user.email "编号+用户名@users.noreply.github.com"`（这个地址在 GitHub → Settings → Emails 里能看到），否则提交记录会带出本机设置的姓名和邮箱。
- GitHub → Settings → Emails：勾选 **Keep my email addresses private** 和 **Block command line pushes that expose my email**。
- 账号资料（头像、Name、Bio、Location）留空或只用笔名。

---

## 改笔名

现在的笔名是「风雷道人」。要改：打开 `site/assets/config.js`，把引号里的字换掉，保存。
然后跑一次 `python build.py`（每页都会写上），再把 `site` 里的东西拖上去。

---

## 以后更新

第一次跑之前装一次：`pip install markdown`

| 要做的事 | 怎么做 |
|---|---|
| 改某一篇的字 | 改 `src/` 里对应的 md → `python build.py` → 把 `site` 里的东西重新拖上去（同名文件会被覆盖） |
| 加新的一篇 | md 放进 `src/`，在 `build.py` 的 `BOOK` 里照样子加一行，再跑 |
| 职官志、舆图有新版 | 什么都不用改，直接跑 `python build.py`——它读的就是 `06_图` 里那两份 |
| 不想被搜索引擎收录 | `build.py` 里 `NOINDEX = False` 改成 `True`，再跑 |
| 网址定了（上线之后） | `build.py` 里 `SITE_URL` 填上网址（如 `https://用户名.github.io/仓库名/`），再跑：各页加上规范网址，并多出一份 `sitemap.xml`，可以交给 Google Search Console |

---

## 各文件夹

| | |
|---|---|
| `src/` | 读者版正文。从设定集剥掉了校订记、待定、拍板、备考、现实原型之类的幕后笔记 |
| `assets/` | 样式和脚本（竖排、夜间、字号） |
| `site/` | 生成出来的网站，**上传的就是它** |

交互图在构建时会自动去掉作者的裁定、指正批注和「修订版」字样。

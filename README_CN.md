# envlint

`.env` 的失败全是静默的：同一个键写两遍，第一行成了死代码；密码的引号写法不同，读出来的东西也不同；
凭 shell 习惯加了 `export`，编排器就再也找不到这个变量。没有任何东西报错——应用带着错的值启动，
所有人都以为它是对的。

**envlint 按严格加载器的视角读这个文件，并指出哪一行会坏、坏在哪。**

## 最值钱的一条

```diff
-export DB_PASSWORD=hunter2
+DB_PASSWORD=
```

`docker compose` 和大多数 dotenv 加载器**不会**剥掉 `export`。键变成了 `export DB_PASSWORD`，
你要的那个变量根本不存在，服务于是用了镜像里的默认值。它只在"有人 source 过 .env"的那台机器上正常。
ENV008 抓的就是这个。

## 规则

12 条针对文件本身：密钥字面量（ENV001）、重复键（ENV002）、未加引号含空格（ENV003）、
未加引号的值里有 `#`（ENV004）、密钥为空（ENV005）、小写键（ENV006）、URL 内嵌口令（ENV007）、
`export` 前缀（ENV008）、值尾部空白（ENV009）、字面 `\n`（ENV010）、引号不闭合（ENV011）、
键不是合法 shell 标识符（ENV012）。另有 1 条需显式开启：`--check-ignored` 时询问 git，
`.env` 已被提交进索引就报 ENV030（不在仓库里或没装 git 时保持静默）。

引号里的值可以跨行（常见于粘贴证书）：读取器会一直拼到闭合引号为止，所有发现仍指向值开始的那一行。
孤立的未闭合引号只报一行 ENV011，不会吞掉文件后面的内容。

旁边存在 example 文件时再加 3 条：本文件有而示例没有的键（ENV020，整份文件只报一条）、
示例里有而本文件缺的键（ENV021）、示例文件里带着真值（ENV022）。

示例文件不判"密钥为空"——空就是它的用途；那里真正要命的是 ENV022。

## 用法

```bash
pip install "git+https://github.com/xuange-hu/envlint@v1"
envlint scan .                    # 文本
envlint scan . --format sarif     # 喂给 code scanning
envlint scan . --fail-on warning  # CI 闸门
envlint scan . --check-ignored    # 额外检查 .env 是否已被 git 跟踪（ENV030）
envlint rules                     # 列出每条规则和理由
```

## 它是车队里的第八个引擎

envlint 是 [**seclint**](https://github.com/xuange-hu/seclint) 背后的第八个引擎：
seclint 按文件名分派、把所有引擎的 SARIF 合并成一份报告，并把"两个以上引擎命中同一行"标成互证。
`.env` 里写了明文口令时，envlint（ENV001）和 secretsweep 会同时命中——这正是 seclint 存在的意义。

## 不做什么

- 不是密钥扫描器：不做熵评估、不联网，那是 secretsweep 的活。envlint 判的是**文件结构**。
- 不是 shell 解析器：只按 dotenv 语义读，不猜 `bash` 会怎么展开。
- 无网络、无依赖、Python 3.10+。

许可证：MIT。

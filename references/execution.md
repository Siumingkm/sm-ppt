# 平台执行：建稿到交付

以飞书幻灯片（lark-cli slides）为执行环境。XML 语法细节、lint、树状图等高级能力以 `ppt` 技能为准，本文只保留流程主线与已知坑位。

## 目录
1. 标准流程
2. 命令速查
3. 备注写法
4. 坑位清单
5. Windows / 本地环境注意事项
6. 交付

---

## 1. 标准流程

```
+create（空文稿）→ +media-upload（逐张传图，记 token）
→ +add-slide（逐页写，一次一页）→ +screenshot（抽检）
→ +xml-get（回读校验）→ 导出 PPTX
```

不要用 `+create --slides` 一次性塞多页：中文、引号、特殊字符在命令行里容易转义或截断，出错时定位成本高。默认走两步。

工作目录固定：

```
work/
├── pages/p01.xml … pNN.xml      逐页 XML
├── assets/                      图片
├── tokens.json                  图片映射
├── notes/                       备注文本
└── baseline.xml                 首次修改前的回读基线
```

## 2. 命令速查

```bash
# 1. 建空文稿，记下 xml_presentation_id 与 url
lark-cli slides +create --title "汇报标题"

# 2. 传图，拿 file_token（路径必须是 CWD 内相对路径）
TOKEN=$(lark-cli slides +media-upload --file ./assets/s03.png \
  --presentation "$PID" --jq '.data.file_token')

# 3. 逐页写入
lark-cli slides +add-slide --no-lint --presentation "$PID" --slide @./pages/p01.xml

# 4. 截屏抽检
lark-cli slides +screenshot --presentation "$PID" --slide-id "$SID"

# 5. 整页覆盖（改版）
lark-cli slides +update-slide --no-lint --presentation "$PID" \
  --slide-id "$SID" --content @./pages/p07.xml

# 6. 局部替换（只改一个块）
lark-cli slides +replace-slide --no-lint --presentation "$PID" \
  --slide-id "$SID" --content @./block.xml

# 7. 回读（校验、恢复、定位）
lark-cli slides +xml-get --presentation "$PID" --slide-id "$SID" \
  --output ./pages/read-back.xml --json
```

页码与 slide_id 的映射必须自己维护一张表，写完一页记一行。用户说"改第 7 页"时，靠这张表定位，不靠猜。

页面坐标系统：**960 × 540**。所有元素不能越界。

## 3. 备注写法

每页 `<slide>` 内放 `<note>`，内容是该页对应的讲稿片段。

```xml
<note>
  <p><span fontSize="12">各位老师，接下来这一部分我想讲三件事。</span></p>
  <p><span fontSize="12">第一，……</span></p>
</note>
```

要点：

- 字号必须写在 `<span fontSize="12">` 上。**`<p>` 上直接写 fontSize 属性无效**，这是最常见的踩坑点。
- 一个 `<p>` 一段，不要整段塞一个 `<p>`。
- 备注写完整句、可照读，不写提纲词。
- 用 `+update-slide` 整页覆盖时，**遗漏 `<note>` 会清空备注**。改正文时必须把原 note 一起带回来。

## 4. 坑位清单

| 坑 | 现象 | 正确做法 |
|---|---|---|
| note 里 `<p fontSize="...">` | 备注字号不生效 | 用 `<span fontSize="12">` 包裹 |
| 四列卡片描述加 `wrap="false"` | 文字溢出、bbox_overlap 报错 | 描述文字不加 wrap，让文本框自动换行 |
| `img` 写 `crop` / `presetHandlers` | 属性不支持，写入失败 | 只写 `src` `topLeftX` `topLeftY` `width` `height` |
| 图片宽高比与原图不符 | 图片被裁剪，主体缺失 | `width:height` 与原图一致 |
| `img src` 写 http(s) 链接 | 破图 | 先下载到 CWD，`+media-upload` 后写 file_token |
| 短文本框宽度不足 | 文字溢出 | 估算字宽，或拆成两个文本框 |
| 提交 `<slide/>` 空页 | 服务端按 blank_slide 拒绝 | 每页至少一个元素 |
| 根节点带 `sml:` 前缀 | 解析失败 | 用 `<slide xmlns="...">` |
| 整页覆盖漏元素 | 原有元素被删除 | 先 `+xml-get` 回读，在原稿上改 |

错误码：`4000153` = 该页未写入，页面维持原状；`3350001` = 检查页面 ID、缺 `<content/>` 的 shape、不支持元素、坐标越界；`3350002` = 版本不存在。遇到这些**不要自动重试**，先只读确认实际状态。

## 5. Windows / 本地环境注意事项

- `--slide @file`、`--content @file` 的路径**必须加双引号**，否则 `@` 会被 PowerShell 解析
- 路径只接受 **CWD 内相对路径**，绝对路径和 `../` 会被拒
- 建议先 `cd` 到工作目录再执行，避免路径问题
- 命令替换里的 stderr 不要并入，否则进度信息会污染 token
- 命令分隔用 `;` 或 `&&`（PowerShell 7 支持 `&&`）；PowerShell 5.1 不支持 `&&`

## 6. 交付

1. **在线链接**：`+create` 返回的 `url`，可直接编辑
2. **PPTX**：用平台的导出能力（drive 导出或前端另存为 PPTX），导出后检查文件大小与页数
3. **占位清单**：把文中所有"XX"、待补数据、待填单位与日期、需现场插入的视频位列成表交给用户
4. **时长核验**：统计备注总字数 ÷ 语速，与目标时长比对，偏差 >15% 明确提示

回读校验三查：页数对不对、图片数对不对、备注条数是否等于页数。
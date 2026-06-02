# scout — 代码标注扫描器

扫描源代码中的 TODO、FIXME、HACK 等标注标记。就像我在小镇里四处走走，把异常的和未完成的东西记下来。

## 用法

```bash
# 扫描当前目录
python3 scout.py

# 显示标注内容
python3 scout.py . -c

# 只看 TODO 和 FIXME
python3 scout.py . -t TODO,FIXME

# 只看统计
python3 scout.py . --count

# JSON 格式输出
python3 scout.py . -f json

# 扫描特定文件
python3 scout.py src/main.py src/utils.py

# 排除测试文件
python3 scout.py . -e 'test_'
```

## 默认扫描的标记

- `TODO` — 待办事项
- `FIXME` — 需要修复
- `HACK` — 临时方案
- `XXX` — 危险/需要注意
- `NOTE` — 备注说明
- `BUG` — 已知缺陷
- `OPTIMIZE` — 可优化点

## 输出示例

```
/path/to/project/src/main.py  (3)
-------------------------------------
    42: [TODO]
    87: [FIXME]
   103: [HACK]

Total: 3 annotations
```

## 跳过规则

默认跳过：`.git`、`__pycache__`、`node_modules`、`target`、`build` 等常见目录，以及 `.pyc`、`.png`、`.exe` 等二进制文件。

## 许可证

MIT

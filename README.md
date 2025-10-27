# IP地理位置解析工具

这是一个用于解析IP地址地理位置信息的Python工具，可以获取IP地址对应的国家、省份、城市、经纬度等数据。

## 功能特点

- 支持单个IP地址和批量IP地址解析
- 使用多个免费的IP地理位置API服务，提高解析成功率
- 支持JSON和CSV格式输出结果
- 内置错误处理和日志记录功能
- 支持多线程批量解析，提高处理效率
- 自动处理API速率限制

## 安装依赖

```bash
pip install requests
```

## 使用方法

### 命令行使用

#### 解析单个IP地址

```bash
python ip_location_parser.py 8.8.8.8
```

#### 解析多个IP地址

```bash
python ip_location_parser.py 8.8.8.8 114.114.114.114 1.1.1.1
```

#### 从文件中读取IP地址列表

```bash
python ip_location_parser.py -f ips.txt
```

#### 指定输出文件和格式

```bash
# 输出为JSON格式
python ip_location_parser.py -f ips.txt -o results.json --format json

# 输出为CSV格式
python ip_location_parser.py -f ips.txt -o results.csv --format csv
```

#### 指定线程数（批量解析时）

```bash
python ip_location_parser.py -f ips.txt --threads 10
```

#### 使用API密钥（可选）

```bash
python ip_location_parser.py -f ips.txt --api-key YOUR_API_KEY
```

### 编程接口使用

```python
from ip_location_parser import IPLocationParser

# 创建解析器实例
parser = IPLocationParser()

# 解析单个IP地址
result = parser.parse_ip_location("8.8.8.8")
print(result)

# 批量解析IP地址
ips = ["8.8.8.8", "114.114.114.114", "1.1.1.1"]
results = parser.parse_batch_ip_locations(ips, output_format="json", output_file="results.json")
```

## 输出格式

### JSON格式示例

```json
[
  {
    "ip": "8.8.8.8",
    "country": "United States",
    "country_code": "US",
    "region": "California",
    "city": "Mountain View",
    "postal_code": "94043",
    "latitude": 37.40599,
    "longitude": -122.0785,
    "timezone": "America/Los_Angeles",
    "isp": "Google LLC",
    "organization": "Google LLC",
    "as": "AS15169 Google LLC",
    "source": "ip-api.com"
  }
]
```

### CSV格式示例

```csv
ip,country,country_code,region,city,postal_code,latitude,longitude,timezone,isp,organization,as,source
8.8.8.8,United States,US,California,Mountain View,94043,37.40599,-122.0785,America/Los_Angeles,Google LLC,Google LLC,AS15169 Google LLC,ip-api.com
```

## 支持的API服务

工具使用以下免费的IP地理位置API服务：

1. **ip-api.com** - 每分钟最多45次请求
2. **ipinfo.io** - 每月最多50,000次请求（需要API密钥以获得更高限额）
3. **ip-api.co** - 每天最多1000次请求

工具会自动在这些API之间切换，以避免速率限制并提高解析成功率。

## 注意事项

1. 免费API服务可能有请求限制，请合理使用。
2. 某些IP地址（如内网IP、特殊用途IP）可能无法解析。
3. 解析结果的准确性取决于所使用的API服务。
4. 批量解析大量IP地址时，请适当增加线程数以提高效率，但不要设置过高以避免被API服务限制。

## 错误处理

工具内置了完善的错误处理机制：

- 自动重试失败的请求
- 在API之间切换以避免速率限制
- 记录解析失败的IP地址
- 生成详细的日志信息

## 日志文件

工具会在当前目录下生成 `ip_geolocation.log` 日志文件，记录解析过程中的详细信息。

## 示例文件

### ips.txt 示例

```
8.8.8.8
114.114.114.114
1.1.1.1
208.67.222.222
180.76.76.76
```

## 常见问题

### Q: 为什么某些IP地址解析失败？

A: 可能的原因包括：

- IP地址格式不正确
- IP地址是内网地址或特殊用途地址
- API服务暂时不可用
- 达到了API服务的请求限制

### Q: 如何提高解析成功率？

A: 可以：

- 为ipinfo.io提供API密钥
- 减少线程数以避免请求过快
- 增加重试次数（需要修改代码）

### Q: 如何处理大量IP地址？

A: 建议将IP地址列表保存在文件中，然后使用批量解析功能，并适当调整线程数。

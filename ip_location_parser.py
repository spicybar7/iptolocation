#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IP地理位置解析工具
功能：解析IP地址的地理位置信息，包括国家、省份、城市、经纬度等数据
"""

import requests
import json
import csv
import argparse
import sys
import time
from typing import Dict, List, Optional, Union
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ip_geolocation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class IPLocationParser:
    """IP地理位置解析器"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化IP地理位置解析器
        
        Args:
            api_key: API密钥，某些服务可能需要
        """
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # 免费的IP地理位置API列表
        self.apis = [
            {
                'name': 'ip-api.com',
                'url': 'http://ip-api.com/json/{ip}',
                'fields': 'status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,query',
                'rate_limit': 45  # 每分钟最多45次请求
            },
            {
                'name': 'ipinfo.io',
                'url': 'https://ipinfo.io/{ip}/json',
                'rate_limit': 50,  # 每月最多50,000次请求
                'token': api_key  # 可选的API令牌
            },
            {
                'name': 'ip-api.co',
                'url': 'https://ip-api.co/json/{ip}',
                'rate_limit': 1000  # 每天最多1000次请求
            }
        ]
        
        self.current_api_index = 0
        self.last_request_time = 0
        
    def _get_current_api(self) -> Dict:
        """获取当前使用的API配置"""
        return self.apis[self.current_api_index]
    
    def _switch_api(self):
        """切换到下一个API"""
        self.current_api_index = (self.current_api_index + 1) % len(self.apis)
        logger.info(f"切换到API: {self._get_current_api()['name']}")
    
    def _respect_rate_limit(self):
        """遵守API速率限制"""
        current_api = self._get_current_api()
        current_time = time.time()
        
        # 简单的速率限制处理
        if current_time - self.last_request_time < 1.0:
            time.sleep(1.0 - (current_time - self.last_request_time))
        
        self.last_request_time = time.time()
    
    def _parse_ip_api_response(self, response: Dict) -> Dict:
        """解析ip-api.com的响应"""
        if response.get('status') == 'success':
            return {
                'ip': response.get('query'),
                'country': response.get('country'),
                'country_code': response.get('countryCode'),
                'region': response.get('regionName'),
                'city': response.get('city'),
                'postal_code': response.get('zip'),
                'latitude': response.get('lat'),
                'longitude': response.get('lon'),
                'timezone': response.get('timezone'),
                'isp': response.get('isp'),
                'organization': response.get('org'),
                'as': response.get('as'),
                'source': 'ip-api.com'
            }
        return None
    
    def _parse_ipinfo_response(self, response: Dict) -> Dict:
        """解析ipinfo.io的响应"""
        if 'bogon' in response and response['bogon']:
            logger.warning(f"检测到无效IP: {response.get('ip', 'Unknown')}")
            return None
            
        loc = response.get('loc', '').split(',')
        latitude = float(loc[0]) if len(loc) > 0 else None
        longitude = float(loc[1]) if len(loc) > 1 else None
        
        return {
            'ip': response.get('ip'),
            'country': response.get('country'),
            'country_code': response.get('country_code'),
            'region': response.get('region'),
            'city': response.get('city'),
            'postal_code': response.get('postal'),
            'latitude': latitude,
            'longitude': longitude,
            'timezone': response.get('timezone'),
            'organization': response.get('org'),
            'as': response.get('asn'),
            'hostname': response.get('hostname'),
            'source': 'ipinfo.io'
        }
    
    def _parse_ip_api_co_response(self, response: Dict) -> Dict:
        """解析ip-api.co的响应"""
        if response.get('status') == 'success':
            return {
                'ip': response.get('ip'),
                'country': response.get('country'),
                'country_code': response.get('country_code'),
                'region': response.get('region'),
                'city': response.get('city'),
                'postal_code': response.get('postal'),
                'latitude': response.get('latitude'),
                'longitude': response.get('longitude'),
                'timezone': response.get('time_zone'),
                'organization': response.get('organisation'),
                'as': response.get('asn'),
                'source': 'ip-api.co'
            }
        return None
    
    def parse_ip_location(self, ip: str, max_retries: int = 3) -> Optional[Dict]:
        """
        解析单个IP地址的地理位置信息
        
        Args:
            ip: 要解析的IP地址
            max_retries: 最大重试次数
            
        Returns:
            包含地理位置信息的字典，解析失败返回None
        """
        if not self._is_valid_ip(ip):
            logger.error(f"无效的IP地址: {ip}")
            return None
        
        original_api_index = self.current_api_index
        
        for attempt in range(max_retries):
            try:
                api_config = self._get_current_api()
                self._respect_rate_limit()
                
                url = api_config['url'].format(ip=ip)
                params = {}
                
                # 为特定API添加参数
                if api_config['name'] == 'ip-api.com':
                    params['fields'] = api_config['fields']
                elif api_config['name'] == 'ipinfo.io' and api_config.get('token'):
                    params['token'] = api_config['token']
                
                logger.info(f"正在使用 {api_config['name']} 解析IP: {ip}")
                response = self.session.get(url, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                
                # 根据API类型解析响应
                if api_config['name'] == 'ip-api.com':
                    result = self._parse_ip_api_response(data)
                elif api_config['name'] == 'ipinfo.io':
                    result = self._parse_ipinfo_response(data)
                elif api_config['name'] == 'ip-api.co':
                    result = self._parse_ip_api_co_response(data)
                else:
                    result = None
                
                if result:
                    logger.info(f"成功解析IP {ip}: {result.get('city', 'Unknown')}, {result.get('country', 'Unknown')}")
                    return result
                else:
                    logger.warning(f"API {api_config['name']} 无法解析IP {ip}, 尝试下一个API")
                    self._switch_api()
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                self._switch_api()
            except ValueError as e:
                logger.error(f"JSON解析失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                self._switch_api()
            except Exception as e:
                logger.error(f"未知错误 (尝试 {attempt + 1}/{max_retries}): {e}")
                self._switch_api()
        
        # 恢复原始API索引
        self.current_api_index = original_api_index
        logger.error(f"无法解析IP地址: {ip}")
        return None
    
    def _is_valid_ip(self, ip: str) -> bool:
        """验证IP地址是否有效"""
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        
        try:
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            return True
        except ValueError:
            return False
    
    def parse_batch_ip_locations(self, ips: List[str], max_workers: int = 5, 
                                 output_format: str = 'json', output_file: str = None) -> List[Dict]:
        """
        批量解析IP地址的地理位置信息
        
        Args:
            ips: IP地址列表
            max_workers: 最大线程数
            output_format: 输出格式 ('json' 或 'csv')
            output_file: 输出文件名
            
        Returns:
            包含所有IP地理位置信息的列表
        """
        results = []
        failed_ips = []
        
        logger.info(f"开始批量解析 {len(ips)} 个IP地址")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            future_to_ip = {executor.submit(self.parse_ip_location, ip): ip for ip in ips}
            
            # 处理完成的任务
            for future in as_completed(future_to_ip):
                ip = future_to_ip[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                    else:
                        failed_ips.append(ip)
                except Exception as e:
                    logger.error(f"解析IP {ip} 时发生异常: {e}")
                    failed_ips.append(ip)
        
        # 输出结果
        if output_file:
            self._save_results(results, output_format, output_file)
        
        logger.info(f"批量解析完成: 成功 {len(results)} 个, 失败 {len(failed_ips)} 个")
        
        if failed_ips:
            logger.warning(f"以下IP地址解析失败: {', '.join(failed_ips[:10])}{'...' if len(failed_ips) > 10 else ''}")
        
        return results
    
    def _save_results(self, results: List[Dict], output_format: str, output_file: str):
        """保存结果到文件"""
        try:
            if output_format.lower() == 'json':
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
                logger.info(f"结果已保存到JSON文件: {output_file}")
            
            elif output_format.lower() == 'csv':
                if not results:
                    logger.warning("没有结果可保存")
                    return
                
                # 获取所有可能的字段
                all_fields = set()
                for result in results:
                    all_fields.update(result.keys())
                
                # 按照常用顺序排序字段
                field_order = ['ip', 'country', 'country_code', 'region', 'city', 
                              'postal_code', 'latitude', 'longitude', 'timezone',
                              'isp', 'organization', 'as', 'hostname', 'source']
                
                # 添加未在预定义顺序中的字段
                ordered_fields = [f for f in field_order if f in all_fields]
                remaining_fields = [f for f in all_fields if f not in field_order]
                ordered_fields.extend(remaining_fields)
                
                with open(output_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=ordered_fields)
                    writer.writeheader()
                    writer.writerows(results)
                
                logger.info(f"结果已保存到CSV文件: {output_file}")
            
            else:
                logger.error(f"不支持的输出格式: {output_format}")
        
        except Exception as e:
            logger.error(f"保存结果时发生错误: {e}")


def load_ips_from_file(file_path: str) -> List[str]:
    """从文件中加载IP地址列表"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            ips = [line.strip() for line in f if line.strip()]
        return ips
    except Exception as e:
        logger.error(f"从文件 {file_path} 加载IP地址时发生错误: {e}")
        return []


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='IP地理位置解析工具')
    parser.add_argument('ips', nargs='*', help='要解析的IP地址')
    parser.add_argument('-f', '--file', help='包含IP地址的文件，每行一个IP')
    parser.add_argument('-o', '--output', help='输出文件名')
    parser.add_argument('--format', choices=['json', 'csv'], default='json', 
                       help='输出格式 (默认: json)')
    parser.add_argument('--api-key', help='API密钥 (可选)')
    parser.add_argument('--threads', type=int, default=5, 
                       help='批量解析时的线程数 (默认: 5)')
    
    args = parser.parse_args()
    
    # 获取要解析的IP地址列表
    ips = []
    if args.file:
        ips.extend(load_ips_from_file(args.file))
    ips.extend(args.ips)
    
    if not ips:
        logger.error("请提供要解析的IP地址")
        parser.print_help()
        sys.exit(1)
    
    # 创建解析器实例
    parser_instance = IPLocationParser(api_key=args.api_key)
    
    # 解析IP地址
    if len(ips) == 1:
        # 单个IP解析
        result = parser_instance.parse_ip_location(ips[0])
        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            logger.error(f"无法解析IP地址: {ips[0]}")
            sys.exit(1)
    else:
        # 批量IP解析
        results = parser_instance.parse_batch_ip_locations(
            ips, 
            max_workers=args.threads,
            output_format=args.format,
            output_file=args.output
        )
        
        # 如果没有指定输出文件，则打印到标准输出
        if not args.output:
            if args.format == 'json':
                print(json.dumps(results, ensure_ascii=False, indent=2))
            else:
                # CSV格式打印到标准输出不太实用，所以这里只打印摘要
                print(f"成功解析 {len(results)} 个IP地址")


if __name__ == '__main__':
    main()
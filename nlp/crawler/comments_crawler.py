import requests
import json
import csv
import time
import random
import os
from typing import List, Dict


class CtripCommentScraper:
    """携程景点评论爬虫"""

    def __init__(self, poi_id: int = 75595, data_dir: str = None, cookies_str: str = None):
        """
        初始化爬虫

        Args:
            poi_id: 景点POI ID（故宫=75595）
            data_dir: 数据保存目录，默认为当前模块下的 data 文件夹
            cookies_str: Cookie字符串，从浏览器复制
        """
        self.poi_id = poi_id
        self.base_url = "https://m.ctrip.com/restapi/soa2/13444/json/getCommentCollapseList"
        self.session = requests.Session()

        # 从Cookie中提取GUID作为cid
        self.cid = ""
        if cookies_str:
            for item in cookies_str.split(';'):
                item = item.strip()
                if '=' in item:
                    key, value = item.split('=', 1)
                    self.session.cookies.set(key.strip(), value.strip())
                    if key.strip() == 'GUID':
                        self.cid = value

        # 设置请求头
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Content-Type': 'application/json',
            'Origin': 'https://you.ctrip.com',
            'Cookieorigin': 'https://you.ctrip.com',
            'Referer': 'https://you.ctrip.com/sight/beijing1/229.html?renderPlatform=',
            'Priority': 'u=1, i',
            'Sec-Ch-Ua': '"Not A(Brand";v="8", "Chromium";v="132", "Google Chrome";v="132"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
        }

        # 设置保存目录
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(__file__), "data")
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    def _make_trace_id(self) -> str:
        """生成x-traceID"""
        ts = int(time.time() * 1000)
        return f"{self.cid}-{ts}-{random.randint(1000, 9999)}"

    def fetch_comments_page(self, page_index: int = 1, page_size: int = 10, star_type: int = 0) -> Dict:
        """
        获取单页评论

        Args:
            page_index: 页码
            page_size: 每页数量
            star_type: 评分筛选 0=全部 10=差评(1-2星)

        Returns:
            API返回的JSON数据
        """
        if not self.cid:
            print("错误: 缺少GUID，请提供Cookie或直接设置GUID")
            return {}

        trace_id = self._make_trace_id()

        params = {
            '_fxpcqlniredt': self.cid,
            'x-traceID': trace_id,
        }

        payload = {
            'arg': {
                'channelType': 2,
                'collapseType': 0,
                'commentTagId': 0,
                'pageIndex': page_index,
                'pageSize': page_size,
                'poiId': self.poi_id,
                'sortType': 6,
                'sourceType': 1,
                'starType': star_type,
                'head': {
                    'cid': self.cid,
                    'ctok': '',
                    'cver': '1.0',
                    'lang': '01',
                    'sid': '8888',
                    'syscode': '09',
                    'auth': '',
                    'xsid': '',
                    'extension': [],
                }
            }
        }

        try:
            response = self.session.post(
                self.base_url,
                params=params,
                json=payload,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException as e:
            print(f"请求失败: {e}")
            return {}
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return {}

    def parse_comments(self, data: Dict) -> List[Dict]:
        """
        解析评论数据

        Args:
            data: API返回的原始数据

        Returns:
            解析后的评论列表
        """
        comments = []
        result = data.get('result', {})

        if not result:
            return comments

        items = result.get('items', [])

        for item in items:
            try:
                # 从 userInfo 中提取用户名
                user_info = item.get('userInfo', {})
                user_name = user_info.get('userNick', '') if isinstance(user_info, dict) else ''

                comment = {
                    'poi_id': str(self.poi_id),
                    'comment_id': item.get('commentId', ''),
                    'user_name': user_name,
                    'content': item.get('content', '').strip(),
                    'rating': item.get('score', 0),
                    'date': item.get('publishTime', ''),
                    'useful_count': item.get('usefulCount', 0),
                    'reply_count': item.get('replyCount', 0),
                    'travel_type': item.get('touristType', 0),
                    'ip_located': item.get('ipLocatedName', ''),
                    'images': [img.get('imageSrcUrl', '') for img in item.get('images', []) if isinstance(img, dict)],
                }
                if comment.get('content'):
                    comments.append(comment)
            except Exception as e:
                print(f"解析单条评论出错: {e}")
                continue

        return comments

    def scrape_all_comments(self, max_pages: int = 20, page_size: int = 10, star_type: int = 0) -> List[Dict]:
        """
        爬取所有评论

        Args:
            max_pages: 最大页数
            page_size: 每页数量
            star_type: 评分筛选 0=全部 10=差评(1-2星)

        Returns:
            所有评论列表
        """
        all_comments = []

        star_desc = {0: "全部", 10: "差评(1-2星)"}
        print(f"开始爬取携程景点 POI {self.poi_id} 的{star_desc.get(star_type, '')}评论...")

        for page in range(1, max_pages + 1):
            print(f"\n正在爬取第 {page} 页...")

            data = self.fetch_comments_page(page, page_size, star_type)

            if not data:
                print(f"第 {page} 页无响应数据，停止爬取")
                break

            ack = data.get('ResponseStatus', {}).get('Ack', '')
            if ack != 'Success':
                print(f"接口返回异常: {ack}")
                errors = data.get('ResponseStatus', {}).get('Errors', [])
                if errors:
                    print(f"  错误: {errors}")
                break

            result = data.get('result', {})
            total = result.get('totalCount', 0)
            if page == 1:
                print(f"总评论数: {total}")

            comments = self.parse_comments(data)
            all_comments.extend(comments)

            print(f"本页获取 {len(comments)} 条评论，累计 {len(all_comments)} 条")

            if not comments or len(comments) < page_size:
                print("已到达最后一页")
                break

            if len(all_comments) >= 200:
                print("已获取200条评论，完成目标")
                break

            delay = random.uniform(1.5, 3)
            print(f"等待 {delay:.2f} 秒...")
            time.sleep(delay)

        print(f"\n爬取完成！共获取 {len(all_comments)} 条评论")
        return all_comments

    def save_to_json(self, comments: List[Dict], filename: str = None):
        """保存到JSON文件，保存在 data 目录下"""
        if filename is None:
            filename = f"ctrip_poi_{self.poi_id}_comments"

        filepath = os.path.join(self.data_dir, f"{filename}.json")
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(comments, f, ensure_ascii=False, indent=2)

        print(f"JSON已保存: {filepath}")

    def save_to_csv(self, comments: List[Dict], filename: str = None):
        """保存到CSV文件，保存在 data 目录下"""
        if not comments:
            print("无数据可保存")
            return

        if filename is None:
            filename = f"ctrip_poi_{self.poi_id}_comments"

        filepath = os.path.join(self.data_dir, f"{filename}.csv")

        fieldnames = [
            'comment_id', 'user_name', 'content', 'rating',
            'date', 'useful_count', 'reply_count',
            'travel_type', 'ip_located',
        ]

        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for comment in comments:
                row = {field: comment.get(field, '') for field in fieldnames}
                writer.writerow(row)

        print(f"CSV已保存: {filepath}")

    def print_statistics(self, comments: List[Dict]):
        """打印统计信息"""
        if not comments:
            print("无数据")
            return

        ratings = [c.get('rating', 0) for c in comments if c.get('rating', 0) > 0]

        print("\n" + "=" * 50)
        print("统计信息:")
        print(f"总评论数: {len(comments)}")
        if ratings:
            print(f"平均评分: {sum(ratings) / len(ratings):.2f} 分")
        print(f"最高评分: {max(ratings) if ratings else 0}")
        print(f"最低评分: {min(ratings) if ratings else 0}")

        print("\n评分分布:")
        rating_dist = {}
        for r in ratings:
            rating_dist[r] = rating_dist.get(r, 0) + 1
        for star in sorted(rating_dist.keys()):
            count = rating_dist[star]
            bar = "*" * (count // 10 + 1)
            print(f"  {star}星: {count} 条 {bar}")

        print("\n评论示例:")
        for i, comment in enumerate(comments[:3], 1):
            content = comment.get('content', '')[:80]
            print(f"{i}. {comment.get('user_name', '匿名')} ({comment.get('rating', 0)}星): {content}...")


def main():
    """主函数"""
    POI_ID = 75595          # 故宫的POI ID
    MAX_PAGES = 20          # 最多爬取页数

    # 从浏览器复制完整的Cookie字符串
    COOKIE_STR = "GUID=09031071417164250002; UBT_VID=1774083915265.9051XnfOFTrP; MKT_CKID=1774083916420.1uumj.5g5r; _RGUID=de4f1aba-7a59-4654-8652-cbf871d784f7; nfes_isSupportWebP=1; _ubtstatus=%7B%22vid%22%3A%221774083915265.9051XnfOFTrP%22%2C%22sid%22%3A1%2C%22pvid%22%3A8%2C%22pid%22%3A600001375%7D; _bfaStatusPVSend=1; _bfaStatus=send; _bfa=1.1774083915265.9051XnfOFTrP.1.1780570000994.1780570009364.4.2.290510; _jzqco=%7C%7C%7C%7C1780570001811%7C1.1515853223.1774083916422.1780570001607.1780570009856.1780570001607.1780570009856.0.0.0.6.6"

    scraper = CtripCommentScraper(poi_id=POI_ID, cookies_str=COOKIE_STR)

    # 1. 爬取差评（starType=10 表示1-2星）
    print("=" * 50)
    print("第一步：爬取差评(1-2星)")
    bad_comments = scraper.scrape_all_comments(max_pages=MAX_PAGES, star_type=10)

    if not bad_comments:
        print("未获取到差评数据")
        return

    # 2. 读取已有的JSON文件
    json_path = os.path.join(scraper.data_dir, f"ctrip_poi_{POI_ID}_comments.json")
    csv_path = os.path.join(scraper.data_dir, f"ctrip_poi_{POI_ID}_comments.csv")

    all_comments = []
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            all_comments = json.load(f)
        print(f"\n已有的评论: {len(all_comments)} 条")

    # 3. 合并，去重（按 comment_id）
    existing_ids = {c.get('comment_id') for c in all_comments}
    new_count = 0
    for c in bad_comments:
        if c.get('comment_id') not in existing_ids:
            all_comments.append(c)
            existing_ids.add(c.get('comment_id'))
            new_count += 1

    print(f"新增差评: {new_count} 条，总计: {len(all_comments)} 条")

    # 4. 保存合并后的文件
    scraper.save_to_json(all_comments)
    scraper.save_to_csv(all_comments)
    scraper.print_statistics(all_comments)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
腾讯云TBaaS长安链成绩单存证验证 - Python SDK方案
基于您已成功的手动流程实现自动化。
"""

import hashlib
import json
import sys
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.tbaas.v20180416 import tbaas_client, models


class TBaaSDemo:
    def __init__(self, config_path: str = "tbaas_config.json"):
        """初始化，加载配置"""
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"❌ 找不到配置文件: {config_path}")
            print("请创建 tbaas_config.json 文件，格式见下文。")
            sys.exit(1)

        # 从配置中读取关键信息
        self.secret_id = self.config.get("SecretId")
        self.secret_key = self.config.get("SecretKey")
        self.region = self.config.get("Region", "ap-beijing")
        self.cluster_id = self.config.get("ClusterId")  # 网络ID
        self.chain_id = self.config.get("ChainId")  # 链ID
        self.contract_name = self.config.get("ContractName", "ChainMakerDemo")

        # 验证必要配置
        if not all([self.secret_id, self.secret_key, self.cluster_id, self.chain_id]):
            print("❌ 配置不完整，请检查SecretId, SecretKey, ClusterId, ChainId")
            sys.exit(1)

        # 初始化腾讯云客户端
        try:
            cred = credential.Credential(self.secret_id, self.secret_key)
            self.client = tbaas_client.TbaasClient(cred, self.region)
            print("✅ 腾讯云TBaaS客户端初始化成功")
        except Exception as e:
            print(f"❌ 初始化客户端失败: {e}")
            sys.exit(1)

    def calculate_file_hash(self, file_path: str) -> str:
        """计算文件的SHA256哈希值"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            file_hash = sha256_hash.hexdigest()
            print(f"✅ 文件哈希计算完成: {file_hash[:16]}...")
            return file_hash
        except Exception as e:
            print(f"❌ 计算文件哈希失败: {e}")
            sys.exit(1)

    def invoke_contract(self, func_name: str, func_param: dict) -> dict:
        """调用链上合约（对应控制台的‘快速上链’）"""
        try:
            req = models.InvokeRequest()
            # 根据腾讯云API文档设置参数
            req.ClusterId = self.cluster_id
            req.ChainId = self.chain_id
            req.ContractName = self.contract_name
            req.FuncName = func_name
            req.FuncParam = json.dumps(func_param, ensure_ascii=False)
            req.AsyncFlag = 0  # 同步调用

            print(f"  调用合约: 方法={func_name}, 参数={func_param}")
            resp = self.client.Invoke(req)

            # 解析响应
            if resp and hasattr(resp, 'Result') and resp.Result.Code == 0:
                tx_id = resp.Result.TxId
                print(f"  ✅ 调用成功，交易ID: {tx_id}")
                return {"success": True, "tx_id": tx_id, "raw": resp}
            else:
                error_msg = getattr(resp.Result, 'Message', 'Unknown error') if resp and hasattr(resp,
                                                                                                 'Result') else 'No response'
                print(f"  ❌ 调用失败: {error_msg}")
                return {"success": False, "error": error_msg}

        except TencentCloudSDKException as e:
            print(f"  ❌ 腾讯云API调用异常: {e}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            print(f"  ❌ 未知错误: {e}")
            return {"success": False, "error": str(e)}

    def query_contract(self, func_name: str, func_param: dict) -> dict:
        """查询链上合约数据（对应控制台的‘查询’）"""
        # 查询与调用的API可能不同，这里使用相同的Invoke，但通过参数区别读写。
        # 根据实际API文档，查询可能用 `Query` 方法。此处沿用调用，因为体验网络`get`方法是只读的。
        return self.invoke_contract(func_name, func_param)

    def run_school_archiving(self, pdf_path: str, student_id: str = "2021010001", gpa: str = "3.7"):
        """模拟学校存证流程"""
        print("\n" + "=" * 50)
        print("阶段一：模拟学校存证")
        print("=" * 50)

        # 1. 计算哈希
        file_hash = self.calculate_file_hash(pdf_path)

        # 2. 存证文件哈希到链上
        print(f"\n📤 存证文件哈希...")
        save_hash_params = {
            "method": "save",
            "key": f"transcript_{student_id}",
            "field": "file_hash",
            "value": file_hash
        }
        result_hash = self.invoke_contract("invoke_contract", save_hash_params)
        if not result_hash.get("success"):
            print("❌ 文件哈希存证失败，流程终止。")
            return None

        tx_id = result_hash.get("tx_id")  # 这是关键的交易ID

        # 3. 存证GPA (可选)
        print(f"\n📤 存证GPA...")
        save_gpa_params = {
            "method": "save",
            "key": f"transcript_{student_id}",
            "field": "gpa",
            "value": gpa
        }
        result_gpa = self.invoke_contract("invoke_contract", save_gpa_params)
        if not result_gpa.get("success"):
            print("⚠️  GPA存证失败，但文件哈希已上链。")

        print(f"\n🎓 学校存证阶段完成。")
        print(f"   交易ID (TxID): {tx_id}")
        print(f"   文件哈希: {file_hash}")
        return {"tx_id": tx_id, "file_hash": file_hash}

    def run_hr_verification(self, pdf_path: str, student_id: str = "2021010001"):
        """模拟HR验证流程"""
        print("\n" + "=" * 50)
        print("阶段二：模拟HR验证")
        print("=" * 50)

        # 1. 重新计算本地文件哈希
        current_hash = self.calculate_file_hash(pdf_path)

        # 2. 从链上查询存证的文件哈希
        print(f"\n🔍 查询链上存证的文件哈希...")
        query_hash_params = {
            "method": "get",
            "key": f"transcript_{student_id}",
            "field": "file_hash"
        }
        query_result = self.query_contract("invoke_contract", query_hash_params)

        if not query_result.get("success"):
            print("❌ 无法从链上查询到数据，验证终止。")
            return {"match": False, "chain_hash": None, "current_hash": current_hash}

        # 解析查询结果。实际返回结构需根据API调整，这里假设结果在返回的Message字段中。
        chain_hash = ""
        try:
            # 尝试从返回的原始数据中解析，这里需要根据实际返回格式调整
            resp_raw = query_result.get("raw")
            if resp_raw and hasattr(resp_raw.Result, 'Result'):
                chain_hash = resp_raw.Result.Result
            elif resp_raw and hasattr(resp_raw.Result, 'Message'):
                chain_hash = resp_raw.Result.Message
        except Exception as e:
            print(f"⚠️  解析链上返回数据时遇到问题: {e}")
            chain_hash = "解析失败"

        print(f"   链上存储的哈希: {chain_hash[:16] if chain_hash else '空'}")
        print(f"   本地当前的哈希: {current_hash[:16]}")

        # 3. 比对
        is_match = (current_hash == chain_hash)
        if is_match:
            print("✅ 验证通过：链上哈希与本地文件当前哈希一致。")
        else:
            print("❌ 验证失败：链上哈希与本地文件当前哈希不一致。")

        return {"match": is_match, "chain_hash": chain_hash, "current_hash": current_hash}

    def run_full_process(self, pdf_path: str):
        """运行完整的存证与验证流程"""
        print("\n🚀 开始执行长安链成绩单存证验证全流程")

        # 学校存证
        archive_result = self.run_school_archiving(pdf_path)
        if not archive_result:
            return

        # 等待几秒，让交易在链上稳定
        import time
        print("\n⏳ 等待交易上链确认...")
        time.sleep(3)

        # HR验证
        verify_result = self.run_hr_verification(pdf_path)

        # 输出最终报告
        print("\n" + "=" * 50)
        print("最终验证报告")
        print("=" * 50)
        print(f"测试文件: {pdf_path}")
        print(f"交易ID: {archive_result.get('tx_id')}")
        print(f"存证时文件哈希: {archive_result.get('file_hash')[:16]}...")
        print(f"验证时文件哈希: {verify_result.get('current_hash')[:16]}...")
        print(
            f"链上查询到的哈希: {verify_result.get('chain_hash')[:16] if verify_result.get('chain_hash') else 'N/A'}...")
        print(f"一致性验证结果: {'✅ 通过' if verify_result.get('match') else '❌ 失败'}")
        print("=" * 50)


def main():
    demo = TBaaSDemo("tbaas_config.json")
    # 请将 ‘test_transcript.pdf’ 替换为您的PDF文件实际路径
    demo.run_full_process("test_transcript.pdf")


if __name__ == "__main__":
    main()
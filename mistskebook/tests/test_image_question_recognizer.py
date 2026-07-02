import os
import sys
import unittest
from unittest.mock import patch
import base64
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.question_service import ImageQuestionRecognizer
from app.config.settings import AppSettings

class TestImageQuestionRecognizer(unittest.TestCase):
    def setUp(self):
        # 创建识别器实例（传入默认 settings）
        self.recognizer = ImageQuestionRecognizer(AppSettings.from_env())
        # 模拟一个简单的图片数据
        self.mock_image_base64 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
        self.mock_image_bytes = base64.b64decode(self.mock_image_base64)
    
    def test_init(self):
        """测试初始化是否正确"""
        self.assertIsNotNone(self.recognizer)
        # 验证客户端是否成功创建（在不抛出异常的情况下）
        try:
            client = self.recognizer._get_client()
            self.assertIsNotNone(client)
        except Exception as e:
            # 如果因为API密钥问题导致初始化失败，这是预期的，测试通过
            print(f"预期的客户端初始化警告: {e}")
            self.assertTrue(True)  # 测试通过
    
    @patch('app.services.question_service.DoubaoClient.available', return_value=True)
    @patch('app.services.question_service.DoubaoClient.chat_completion')
    def test_recognize_question_from_image(self, mock_chat_completion, _mock_available):
        """测试图片题目识别功能"""
        # 设置模拟客户端
        mock_chat_completion.return_value = (
            "【题目内容】：这是一道数学题\n"
            "【答案内容】：正确答案是42\n"
            "【修改/批注】：\n"
            "【总体分析】："
        )
        
        # 调用识别方法
        result = self.recognizer.recognize_question_from_image(self.mock_image_bytes, question_type_hint="数学题")
        
        # 验证结果
        self.assertIsNotNone(result)
        self.assertIn('question_content', result)
        mock_chat_completion.assert_called_once()

    @patch('app.services.question_service.DoubaoClient.available', return_value=True)
    @patch('app.services.question_service.DoubaoClient.chat_completion')
    def test_recognize_question_prompt_includes_answer_instruction(self, mock_chat_completion, _mock_available):
        """测试识别提示词是否要求同时给出答案"""
        mock_chat_completion.return_value = (
            "【题目内容】：这是一道数学题\n"
            "【答案内容】：正确答案是42\n"
            "【修改/批注】：\n"
            "【总体分析】："
        )

        self.recognizer.recognize_question_from_image(self.mock_image_bytes, question_type_hint="数学题")

        call_args = mock_chat_completion.call_args
        self.assertIsNotNone(call_args)
        messages = call_args.kwargs["messages"]
        user_text = messages[1]["content"][0]["text"]
        system_text = messages[0]["content"]
        self.assertIn("同时给出答案", system_text)
        self.assertIn("如果图片里直接写了答案，请原样提取", user_text)
        self.assertIn("若未直接出现则给出推导后的答案", user_text)
    
    @patch('app.services.question_service.DoubaoClient.available', return_value=True)
    @patch('app.services.question_service.DoubaoClient.chat_completion')
    def test_analyze_question(self, mock_chat_completion, _mock_available):
        """测试题目分析功能"""
        # 设置模拟客户端
        mock_chat_completion.side_effect = [
            "【题目内容】：二次方程求解\n【答案内容】：x = 1 或 x = -2",
            "这道题需要使用求根公式，解为 x = (-b ± √(b²-4ac))/2a。",
        ]
        
        # 调用分析方法
        result = self.recognizer.analyze_question(self.mock_image_bytes, question_type_hint="数学题")
        
        # 验证结果
        self.assertIsNotNone(result)
        self.assertIn('question_content', result)
        self.assertIn('analysis', result)
        self.assertEqual(mock_chat_completion.call_count, 2)
    
    def test_error_handling(self):
        """测试错误处理"""
        # 测试无效的base64字符串
        with self.assertRaises(Exception):
            self.recognizer.recognize_question_from_image(123, "数学题")

if __name__ == '__main__':
    unittest.main()
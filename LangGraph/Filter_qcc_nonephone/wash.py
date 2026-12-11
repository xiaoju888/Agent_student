"""
@Description: 批量筛选开业且无电话的企业数据
@Author     : A_XiaoJu
@Time       : 2026/11/25
@Site       :
@File       : filter_none_phone.py
"""

from pathlib import Path

import pandas as pd


# 文件路径配置
FOLDER_PATH = Path(r"C:\Users\admin\Desktop\Filter_NonePhone_2026_11_25")
OUTPUT_PATH = Path(r".source_data/qcc_Nonephone.xlsx")

# 字段配置
COMPANY_FIELD = "企业名称"
PHONE_FIELD = "电话"
STATUS_FIELD = "经营状态"
FILE_FIELD = "文件名"


def filter_excel_data(file_path):
    """
    读取Excel并筛选开业且无电话的企业
    """
    df = pd.read_excel(file_path, header=2, dtype=str)

    # 清洗电话和经营状态字段
    phone = df[PHONE_FIELD].fillna("").str.strip()
    status = df[STATUS_FIELD].fillna("").str.strip()

    # 筛选条件
    is_none_phone = phone.isin(["", "-"])
    is_open = status == "开业"

    # 联合筛选
    result_df = df[is_none_phone & is_open].copy()

    # 添加数据来源文件名
    result_df[FILE_FIELD] = file_path.name

    return result_df


def main():
    data_list = []

    # 遍历目录下所有Excel文件
    for file_path in sorted(FOLDER_PATH.glob("*.xlsx")):

        # 跳过临时文件和汇总文件
        if file_path.name.startswith("~$") or file_path == OUTPUT_PATH:
            continue

        result_df = filter_excel_data(file_path)
        data_list.append(result_df)

        print("文件：{}，筛选数量：{} 条".format(
            file_path.name, len(result_df)
        ))

    if not data_list:
        print("未读取到Excel文件")
        return

    # 合并所有企业数据
    all_df = pd.concat(data_list, ignore_index=True)

    print("合并后数据量：{} 条".format(len(all_df)))

    # 根据企业名称去重
    all_df = all_df.drop_duplicates(
        subset=[COMPANY_FIELD],
        keep="first"
    )

    print("去重后数据量：{} 条".format(len(all_df)))

    # 导出Excel文件
    all_df.to_excel(OUTPUT_PATH, index=False)

    print("数据处理完成")
    print("文件保存路径：{}".format(OUTPUT_PATH))


if __name__ == "__main__":
    main()
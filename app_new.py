import streamlit as st
import pandas as pd
import json
import io
from volunteer_manager import VolunteerManager


# 加载数据
def load_data(file_path):
    data = pd.read_csv(file_path)
    def safe_json_loads(x):
        try:
            # 先将 nan 替换为 null，这样 JSON 可以正确解析
            x = x.replace(': nan,', ': null,').replace(': nan}', ': null}')
            majors_list = json.loads(x.replace("'", '"'))
            # 处理解析后的数据，将 None 替换为 "无"
            for major in majors_list:
                if major.get('remarks') is None:
                    major['remarks'] = '无'
                if major.get('fee') is None:
                    major['fee'] = '无'
            return majors_list
        except json.JSONDecodeError:
            return []  # 返回空列表以处理错误
    data['majors'] = data['majors'].apply(safe_json_loads)
    return data


# 数据筛选函数
def filter_data(data, fee_min, fee_max, keyword, province, vacancy_min, vacancy_max, 
                score_min, score_max, institution_code, fee_filter_enabled, search_filter_enabled, 
                province_filter_enabled, vacancy_filter_enabled, score_filter_enabled, institution_code_filter_enabled):
    filtered_data = data.copy()
    
    if fee_filter_enabled:
        def check_fee_range(majors):
            for major in majors:
                fee = major.get('fee')
                if fee is not None and fee != '无' and isinstance(fee, (int, float)):
                    if fee_min <= fee <= fee_max:
                        return True
            return False
        filtered_data = filtered_data[filtered_data['majors'].apply(check_fee_range)]
    
    if vacancy_filter_enabled:
        def check_vacancy_range(majors):
            total_vacancies = sum(major.get('vacancies', 0) for major in majors 
                                if isinstance(major.get('vacancies'), (int, float)))
            return vacancy_min <= total_vacancies <= vacancy_max
        filtered_data = filtered_data[filtered_data['majors'].apply(check_vacancy_range)]
    
    if score_filter_enabled:
        def check_score_range(row):
            score = row.get('分数线')
            if score is not None and pd.notna(score) and isinstance(score, (int, float)):
                return score_min <= score <= score_max
            return False
        filtered_data = filtered_data[filtered_data.apply(check_score_range, axis=1)]
    
    if search_filter_enabled and keyword:
        filtered_data = filtered_data[
            filtered_data['institution_name'].str.contains(keyword, na=False) |
            filtered_data['majors'].apply(lambda majors: any(keyword in major['major_name'] for major in majors))
        ]
    
    if institution_code_filter_enabled and institution_code:
        filtered_data = filtered_data[
            filtered_data['institution_code'].astype(str).str.contains(institution_code, na=False)
        ]
    
    if province_filter_enabled and province != '全部':
        filtered_data = filtered_data[filtered_data['province'] == province]
    
    return filtered_data


# 展示数据函数
def display_data(data, volunteer_manager):
    for idx, row in data.iterrows():
        total_vacancies = sum(major.get('vacancies', 0) for major in row['majors'] 
                            if major.get('vacancies') is not None)
        
        # 处理分数线显示
        score_display = ""
        if '分数线' in row and pd.notna(row['分数线']) and row['分数线'] != '':
            score_display = f" (分数线: {row['分数线']:.1f})"
        
        # 创建两列布局：标题和添加按钮
        col1, col2 = st.columns([8, 1])
        
        with col1:
            expander_title = (f"{row['institution_code']} - {row['institution_name']} - "
                            f"{row['major_group']} - {row['province']}(总招生人数: {total_vacancies}){score_display}")
        
        with col2:
            # 渲染添加按钮
            volunteer_manager.render_add_button(row, key_suffix=idx)
        
        # 展开详情
        with st.expander(expander_title):
            render_major_details(row['majors'])


def render_major_details(majors):
    """渲染专业详情表格"""
    if majors:
        majors_df = pd.DataFrame(majors)
        majors_df = majors_df.fillna('无')
        
        # 格式化学费显示
        if 'fee' in majors_df.columns:
            majors_df['fee'] = majors_df['fee'].apply(
                lambda x: f"{int(x)}" if isinstance(x, (int, float)) else x
            )
        
        # 重命名列
        column_mapping = {
            'major_code': '专业代码',
            'major_name': '专业名称',
            'fee': '学费（元）',
            'vacancies': '招生人数',
            'remarks': '备注'
        }
        
        columns_to_show = []
        display_df = majors_df.copy()
        
        for eng_col, chin_col in column_mapping.items():
            if eng_col in majors_df.columns:
                columns_to_show.append(chin_col)
                display_df = display_df.rename(columns={eng_col: chin_col})
        
        if columns_to_show:
            st.table(display_df[columns_to_show])
        else:
            st.write("没有可显示的专业信息")
    else:
        st.write("该专业组暂无专业信息")


# 导出Excel函数
def export_to_excel(data):
    try:
        excel_data = []
        for _, row in data.iterrows():
            # 处理分数线信息
            score_info = ""
            if '分数线' in row and pd.notna(row['分数线']) and row['分数线'] != '':
                score_info = f"{row['分数线']:.1f}"
            else:
                score_info = "无"
            
            # 每个专业单独一行
            for major in row['majors']:
                excel_data.append({
                    '院校代码': row['institution_code'],
                    '院校名称': row['institution_name'],
                    '专业组': row['major_group'],
                    '省份': row['province'],
                    '分数线': score_info,
                    '专业代码': major.get('major_code', ''),
                    '专业名称': major.get('major_name', ''),
                    '学费': major.get('fee', ''),
                    '招生人数': major.get('vacancies', ''),
                    '备注': major.get('remarks', '')
                })
        
        df = pd.DataFrame(excel_data)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='筛选结果', index=False)
        
        return True, output.getvalue()
    except Exception as e:
        st.error(f"Excel导出失败: {str(e)}")
        return False, None


# 主程序
def main():
    # 页面配置
    st.set_page_config(page_title="高考志愿填报查询系统", layout="wide")
    
    # 初始化志愿表管理器
    volunteer_manager = VolunteerManager()
    
    # 页面标题
    st.title('高考志愿填报查询系统')
    
    # 页面导航
    if 'page' not in st.session_state:
        st.session_state.page = "查询页面"
    
    # 侧边栏导航
    page = st.sidebar.radio("页面导航", ["查询页面", "志愿表管理"])
    if page != st.session_state.page:
        st.session_state.page = page
    
    # 数据源选择
    st.sidebar.header('数据源选择')
    data_source = st.sidebar.radio('选择数据源', ['物理类', '历史类'])
    
    # 加载数据
    if data_source == '物理类':
        data = load_data('data_physics.csv')
    else:
        data = load_data('data_history.csv')
    
    # 渲染志愿表状态
    volunteer_manager.render_sidebar_status()
    
    # 根据页面选择渲染内容
    if st.session_state.page == "查询页面":
        render_search_page(data, volunteer_manager, data_source)
    elif st.session_state.page == "志愿表管理":
        volunteer_manager.render_management_page()


def render_search_page(data, volunteer_manager, data_source):
    """渲染查询页面"""
    # 筛选条件
    st.sidebar.header('筛选条件')
    
    # 学费筛选
    fee_filter_enabled = st.sidebar.checkbox('启用学费筛选', value=True)
    fee_min_input = st.sidebar.number_input('最低学费', min_value=0, max_value=100000, 
                                          value=0, step=1000, disabled=not fee_filter_enabled)
    fee_max_input = st.sidebar.number_input('最高学费', min_value=0, max_value=100000, 
                                          value=50000, step=1000, disabled=not fee_filter_enabled)
    fee_min_slider, fee_max_slider = st.sidebar.slider('学费区间 (滑动条)', 0, 100000, (0, 50000), 
                                                       disabled=not fee_filter_enabled)
    
    # 确定最终的学费区间
    fee_min = max(fee_min_input, fee_min_slider) if fee_filter_enabled else 0
    fee_max = min(fee_max_input, fee_max_slider) if fee_filter_enabled else 100000
    
    # 搜索筛选
    search_filter_enabled = st.sidebar.checkbox('启用搜索筛选', value=True)
    search_keyword = st.sidebar.text_input('搜索专业名称或院校名称', disabled=not search_filter_enabled)
    
    # 院校代码筛选
    institution_code_filter_enabled = st.sidebar.checkbox('启用院校代码筛选', value=False)
    institution_code = st.sidebar.text_input('院校代码', disabled=not institution_code_filter_enabled, 
                                            help='输入完整或部分院校代码进行筛选')
    
    # 招生人数筛选
    vacancy_filter_enabled = st.sidebar.checkbox('启用招生人数筛选', value=False)
    vacancy_min = st.sidebar.number_input('最少招生人数', min_value=0, max_value=1000, 
                                        value=0, step=1, disabled=not vacancy_filter_enabled)
    vacancy_max = st.sidebar.number_input('最多招生人数', min_value=0, max_value=1000, 
                                        value=100, step=1, disabled=not vacancy_filter_enabled)
    
    # 分数线筛选
    score_filter_enabled = st.sidebar.checkbox('启用分数线筛选', value=False)
    score_min = st.sidebar.number_input('最低分数线', min_value=0.0, max_value=800.0, 
                                      value=400.0, step=1.0, disabled=not score_filter_enabled)
    score_max = st.sidebar.number_input('最高分数线', min_value=0.0, max_value=800.0, 
                                      value=600.0, step=1.0, disabled=not score_filter_enabled)
    
    # 省份筛选
    province_filter_enabled = st.sidebar.checkbox('启用省份筛选', value=True)
    province_options = ['全部'] + list(data['province'].unique())
    selected_province = st.sidebar.selectbox('选择省份', province_options, 
                                           disabled=not province_filter_enabled)
    
    # 应用筛选
    filtered_data = filter_data(data, fee_min, fee_max, search_keyword, selected_province, 
                              vacancy_min, vacancy_max, score_min, score_max, institution_code,
                              fee_filter_enabled, search_filter_enabled, province_filter_enabled, 
                              vacancy_filter_enabled, score_filter_enabled, institution_code_filter_enabled)
    
    # 显示筛选结果统计
    st.write(f"共 {len(filtered_data)} 项筛选结果")
    
    # Excel导出
    if len(filtered_data) > 0:
        excel_success, excel_bytes = export_to_excel(filtered_data)
        if excel_success and excel_bytes:
            st.download_button(
                label="📥 下载筛选结果 (Excel)",
                data=excel_bytes,
                file_name=f"志愿筛选结果_{data_source}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    
    # 显示数据
    display_data(filtered_data, volunteer_manager)


if __name__ == "__main__":
    main()

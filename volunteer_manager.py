import streamlit as st
import pandas as pd
import io
import json
import os


class VolunteerManager:
    def __init__(self):
        # 志愿表保存文件路径
        self.save_file_path = "volunteer_list_save.json"
        
        # 初始化session state
        if 'volunteer_list' not in st.session_state:
            st.session_state.volunteer_list = []
        if 'max_volunteers' not in st.session_state:
            st.session_state.max_volunteers = 20
        if 'data_loaded' not in st.session_state:
            st.session_state.data_loaded = False
        
        # 只在第一次运行时加载本地保存的志愿表
        if not st.session_state.data_loaded:
            self.load_volunteer_list()
            st.session_state.data_loaded = True
    
    def save_volunteer_list(self):
        """保存志愿表到本地文件"""
        try:
            volunteer_data = {
                'volunteer_list': st.session_state.volunteer_list,
                'max_volunteers': st.session_state.max_volunteers,
                'save_time': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            with open(self.save_file_path, 'w', encoding='utf-8') as f:
                json.dump(volunteer_data, f, ensure_ascii=False, indent=2)
            
            st.success(f"志愿表已保存到本地！(保存时间: {volunteer_data['save_time']})")
            return True
        except Exception as e:
            st.error(f"保存志愿表失败: {str(e)}")
            return False
    
    def save_volunteer_list_silent(self):
        """静默保存志愿表到本地文件（不显示成功消息）"""
        try:
            volunteer_data = {
                'volunteer_list': st.session_state.volunteer_list,
                'max_volunteers': st.session_state.max_volunteers,
                'save_time': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            with open(self.save_file_path, 'w', encoding='utf-8') as f:
                json.dump(volunteer_data, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            return False
    
    def load_volunteer_list(self):
        """从本地文件加载志愿表"""
        try:
            if os.path.exists(self.save_file_path):
                with open(self.save_file_path, 'r', encoding='utf-8') as f:
                    volunteer_data = json.load(f)
                
                # 加载志愿表数据
                if 'volunteer_list' in volunteer_data:
                    st.session_state.volunteer_list = volunteer_data['volunteer_list']
                
                # 加载最大志愿数量设置
                if 'max_volunteers' in volunteer_data:
                    st.session_state.max_volunteers = volunteer_data['max_volunteers']
                
                return True, volunteer_data.get('save_time', '未知时间')
        except Exception as e:
            # 如果加载失败，使用默认设置
            st.session_state.volunteer_list = []
            st.session_state.max_volunteers = 20
            return False, str(e)
        
        return False, "无保存文件"
    
    def force_reload_volunteer_list(self):
        """强制重新加载志愿表（用于手动重新加载）"""
        success, info = self.load_volunteer_list()
        if success:
            st.success(f"重新加载成功！(保存时间: {info})")
        else:
            st.error(f"重新加载失败: {info}")
        return success
    
    def delete_save_file(self):
        """删除本地保存文件"""
        try:
            if os.path.exists(self.save_file_path):
                os.remove(self.save_file_path)
                st.success("本地保存文件已删除！")
                return True
            else:
                st.warning("没有找到本地保存文件。")
                return False
        except Exception as e:
            st.error(f"删除保存文件失败: {str(e)}")
            return False
    
    def get_volunteer_count(self):
        """获取当前志愿数量"""
        return len(st.session_state.volunteer_list)
    
    def get_max_volunteers(self):
        """获取最大志愿数量"""
        return st.session_state.max_volunteers
    
    def set_max_volunteers(self, max_count):
        """设置最大志愿数量"""
        st.session_state.max_volunteers = max_count
    
    def is_volunteer_added(self, institution_code, major_group):
        """检查专业组是否已添加"""
        return any(
            item['institution_code'] == institution_code and 
            item['major_group'] == major_group 
            for item in st.session_state.volunteer_list
        )
    
    def is_volunteer_list_full(self):
        """检查志愿表是否已满"""
        return len(st.session_state.volunteer_list) >= st.session_state.max_volunteers
    
    def add_volunteer(self, row):
        """添加专业组到志愿表"""
        if self.is_volunteer_list_full():
            st.error("志愿表已满，无法添加更多志愿！")
            return False
        
        if self.is_volunteer_added(row['institution_code'], row['major_group']):
            st.warning("该专业组已在志愿表中！")
            return False
        
        # 计算总招生人数
        total_vacancies = sum(
            major.get('vacancies', 0) for major in row['majors'] 
            if major.get('vacancies') is not None
        )
        
        volunteer_item = {
            'institution_code': row['institution_code'],
            'institution_name': row['institution_name'],
            'major_group': row['major_group'],
            'province': row['province'],
            'score': row.get('分数线', '无'),
            'majors': row['majors'],
            'total_vacancies': total_vacancies
        }
        
        st.session_state.volunteer_list.append(volunteer_item)
        st.success(f"已添加：{row['institution_name']} - {row['major_group']}")
        
        # 添加成功后自动保存
        self.save_volunteer_list_silent()
        return True
    
    def remove_volunteer(self, index):
        """删除指定位置的志愿"""
        if 0 <= index < len(st.session_state.volunteer_list):
            removed_item = st.session_state.volunteer_list.pop(index)
            st.success(f"已删除：{removed_item['institution_name']} - {removed_item['major_group']}")
            # 删除后自动保存
            self.save_volunteer_list_silent()
            return True
        return False
    
    def move_volunteer_up(self, index):
        """将志愿向上移动"""
        if index > 0:
            volunteer_list = st.session_state.volunteer_list
            volunteer_list[index], volunteer_list[index-1] = volunteer_list[index-1], volunteer_list[index]
            # 移动后自动保存
            self.save_volunteer_list_silent()
            return True
        return False
    
    def move_volunteer_down(self, index):
        """将志愿向下移动"""
        volunteer_list = st.session_state.volunteer_list
        if index < len(volunteer_list) - 1:
            volunteer_list[index], volunteer_list[index+1] = volunteer_list[index+1], volunteer_list[index]
            # 移动后自动保存
            self.save_volunteer_list_silent()
            return True
        return False
    
    def clear_volunteers(self):
        """清空志愿表"""
        st.session_state.volunteer_list = []
        # 清空后自动保存
        self.save_volunteer_list_silent()
        st.success("志愿表已清空并保存！")
    
    def get_volunteer_list(self):
        """获取志愿表列表"""
        return st.session_state.volunteer_list
    
    def render_add_button(self, row, key_suffix=""):
        """渲染添加按钮"""
        already_added = self.is_volunteer_added(row['institution_code'], row['major_group'])
        is_full = self.is_volunteer_list_full()
        
        if already_added:
            return st.button("✓", disabled=True, help="已添加到志愿表", key=f"added_{key_suffix}")
        elif is_full:
            return st.button("➕", disabled=True, help="志愿表已满", key=f"full_{key_suffix}")
        else:
            if st.button("➕", help="添加到志愿表", key=f"add_{key_suffix}"):
                if self.add_volunteer(row):
                    st.rerun()
                return True
        return False
    
    def render_sidebar_status(self):
        """渲染侧边栏状态"""
        st.sidebar.header('志愿表设置')
        
        # 最大志愿数量设置
        new_max = st.sidebar.number_input(
            '志愿表上限', 
            min_value=1, 
            max_value=50, 
            value=self.get_max_volunteers(), 
            step=1
        )
        if new_max != self.get_max_volunteers():
            self.set_max_volunteers(new_max)
        
        # 显示当前状态
        st.sidebar.subheader(f'当前志愿表 ({self.get_volunteer_count()}/{self.get_max_volunteers()})')
        
        if st.session_state.volunteer_list:
            for i, item in enumerate(st.session_state.volunteer_list[:5]):  # 只显示前5个
                st.sidebar.write(f"{i+1}. {item['institution_name']}-{item['major_group']}")
            if len(st.session_state.volunteer_list) > 5:
                st.sidebar.write("...")
            
            # 快速保存按钮
            if st.sidebar.button("💾 快速保存", help="保存当前志愿表到本地"):
                self.save_volunteer_list()
                st.rerun()
        else:
            st.sidebar.write("暂无志愿")
        
        # 显示保存状态
        if os.path.exists(self.save_file_path):
            st.sidebar.success("✅ 已有本地保存")
        else:
            st.sidebar.info("💡 建议保存志愿表")
    
    def render_management_page(self):
        """渲染志愿表管理页面"""
        st.header("志愿表管理")
        
        # 显示加载状态信息
        if os.path.exists(self.save_file_path):
            try:
                with open(self.save_file_path, 'r', encoding='utf-8') as f:
                    save_data = json.load(f)
                save_time = save_data.get('save_time', '未知时间')
                st.info(f"📁 已加载本地保存的志愿表 (保存时间: {save_time})")
            except:
                st.warning("⚠️ 本地保存文件存在但无法读取")
        
        if not st.session_state.volunteer_list:
            st.info("志愿表为空，请先在查询页面添加志愿。")
            return
        
        st.write(f"当前志愿数量: {self.get_volunteer_count()}/{self.get_max_volunteers()}")
        
        # 操作按钮
        col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
        
        with col1:
            if st.button("💾 保存志愿表", type="primary"):
                self.save_volunteer_list()
                st.rerun()
        
        with col2:
            if st.button("🗑 清空志愿表", type="secondary"):
                self.clear_volunteers()
                st.rerun()
        
        with col3:
            if st.button("🏠 返回查询页面"):
                st.session_state.page = "查询页面"
                st.rerun()
        
        with col4:
            # 导出志愿表
            if st.session_state.volunteer_list:
                excel_data = self.export_volunteer_list()
                st.download_button(
                    label="📥 导出Excel",
                    data=excel_data,
                    file_name=f"我的志愿表_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        
        # 高级操作
        with st.expander("🔧 高级操作"):
            col_a, col_b = st.columns([1, 1])
            with col_a:
                if st.button("🔄 重新加载保存文件"):
                    self.force_reload_volunteer_list()
                    st.rerun()
            
            with col_b:
                if st.button("🗂 删除本地保存", type="secondary"):
                    self.delete_save_file()
        
        st.write("---")
        
        # 志愿列表显示和管理
        for i, item in enumerate(st.session_state.volunteer_list):
            self.render_volunteer_item(i, item)
    
    def render_volunteer_item(self, index, item):
        """渲染单个志愿项目"""
        col1, col2, col3, col4 = st.columns([1, 6, 1, 1])
        
        with col1:
            st.write(f"**{index+1}**")
        
        with col2:
            score_text = f" (分数线: {item['score']})" if item['score'] != '无' else ""
            st.write(f"{item['institution_name']} - {item['major_group']} - {item['province']}{score_text}")
        
        with col3:
            # 上移和下移按钮
            if index > 0:
                if st.button("↑", key=f"up_{index}", help="上移"):
                    self.move_volunteer_up(index)
                    st.rerun()
            
            if index < len(st.session_state.volunteer_list) - 1:
                if st.button("↓", key=f"down_{index}", help="下移"):
                    self.move_volunteer_down(index)
                    st.rerun()
        
        with col4:
            # 删除按钮
            if st.button("🗑", key=f"delete_{index}", help="删除"):
                self.remove_volunteer(index)
                st.rerun()
        
        # 显示专业详情
        with st.expander(f"查看专业详情"):
            self.render_major_details(item['majors'])
    
    def render_major_details(self, majors):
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
    
    def export_volunteer_list(self):
        """导出志愿表为Excel，包含所有专业详细信息"""
        volunteer_data = []
        
        for i, item in enumerate(st.session_state.volunteer_list):
            # 处理分数线显示
            score_info = item['score'] if item['score'] != '无' else '无'
            
            # 如果有专业信息，为每个专业创建一行
            if item['majors']:
                for major in item['majors']:
                    volunteer_data.append({
                        '志愿序号': i + 1,
                        '院校代码': item['institution_code'],
                        '院校名称': item['institution_name'],
                        '专业组': item['major_group'],
                        '省份': item['province'],
                        '分数线': score_info,
                        '专业组总招生人数': item['total_vacancies'],
                        '专业代码': major.get('major_code', ''),
                        '专业名称': major.get('major_name', ''),
                        '专业学费': major.get('fee', ''),
                        '专业招生人数': major.get('vacancies', ''),
                        '专业备注': major.get('remarks', '')
                    })
            else:
                # 如果没有专业信息，只显示基本信息
                volunteer_data.append({
                    '志愿序号': i + 1,
                    '院校代码': item['institution_code'],
                    '院校名称': item['institution_name'],
                    '专业组': item['major_group'],
                    '省份': item['province'],
                    '分数线': score_info,
                    '专业组总招生人数': item['total_vacancies'],
                    '专业代码': '无专业信息',
                    '专业名称': '无专业信息',
                    '专业学费': '',
                    '专业招生人数': '',
                    '专业备注': ''
                })
        
        volunteer_df = pd.DataFrame(volunteer_data)
        
        # 格式化学费显示
        if '专业学费' in volunteer_df.columns:
            volunteer_df['专业学费'] = volunteer_df['专业学费'].apply(
                lambda x: f"{int(x)}" if isinstance(x, (int, float)) and x != '' else x
            )
        
        # 创建Excel文件
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            volunteer_df.to_excel(writer, sheet_name='我的志愿表', index=False)
        
        return output.getvalue()

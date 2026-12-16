import openpyxl
import json
import re

wb = openpyxl.load_workbook('南投國中115學年度_各社團點名單1116.xlsx', data_only=True)

# 1. Parse presidents sheet
ws_pres = wb['社長']
presidents_data = {}
for r in range(1, 13):
    cname = ws_pres.cell(r, 2).value
    if not cname:
        continue
    cname = str(cname).strip()
    officers = []
    # cols: 3=班級, 4=座號, 5=姓名 | 6=班級, 7=座號, 8=姓名 | 9=班級, 10=座號, 11=姓名
    for offset in [3, 6, 9]:
        cls = ws_pres.cell(r, offset).value
        seat = ws_pres.cell(r, offset + 1).value
        name = ws_pres.cell(r, offset + 2).value
        if cls or seat or name:
            officers.append({
                'class': str(cls).strip() if cls else '',
                'seat': str(seat).strip() if seat else '',
                'name': str(name).strip() if name else ''
            })
    presidents_data[cname] = officers

def parse_info(info_str):
    teacher = ''
    location = ''
    fee = '無'
    time_info = '週二第7-8節'
    if not info_str:
        return teacher, location, fee, time_info
    
    m_t = re.search(r'指導教師[:：]\s*([^\s]+)', info_str)
    if m_t:
        teacher = m_t.group(1)
    
    m_l = re.search(r'地點[:：]\s*([^\s]+)', info_str)
    if m_l:
        location = m_l.group(1)
    
    m_f = re.search(r'費用[:：]\s*([^\s]+)', info_str)
    if m_f:
        fee = m_f.group(1)
    
    return teacher, location, fee, time_info

clubs = []

club_ids = {
    '程式設計社': 'prog',
    '柔道社': 'judo',
    '舞蹈社': 'dance',
    '魔術氣球社': 'magic',
    '桌遊團康社': 'boardgame',
    '自媒體創意社': 'media',
    '羽球社': 'badminton',
    '匹克球社': 'pickleball',
    '桌球社': 'tabletennis',
    '拔河社': 'tugofwar',
    '國樂社': 'chinese_orch',
    '口琴社': 'harmonica',
    '工作表1': 'orch_band'
}

# Standard Tuesday semester dates
tuesday_dates = [
    '2026-10-06',
    '2026-10-13',
    '2026-10-20',
    '2026-10-27',
    '2026-11-03',
    '2026-11-10',
    '2026-11-17',
    '2026-11-24',
    '2026-12-01',
    '2026-12-08',
    '2026-12-15',
    '2026-12-22',
    '2026-12-29',
    '2027-01-05',
    '2027-01-12'
]

sept_dates = ['2026-09-01', '2026-09-08', '2026-09-15', '2026-09-22', '2026-09-29']

target_sheets = [s for s in wb.sheetnames if s != '社長']

for sname in target_sheets:
    ws = wb[sname]
    disp_name = sname
    if sname == '工作表1':
        disp_name = '國樂團(集訓/校隊)'
    cid = club_ids.get(sname, f'club_{len(clubs)+1}')
    
    info_str = ws.cell(2, 1).value or ''
    teacher, location, fee, time_info = parse_info(str(info_str))
    
    officers = []
    for k, v in presidents_data.items():
        if k in sname or sname.startswith(k[:2]):
            officers = v
            break
            
    students = []
    for r in range(5, ws.max_row + 1):
        num = ws.cell(r, 1).value
        cls = ws.cell(r, 2).value
        seat = ws.cell(r, 3).value
        name = ws.cell(r, 4).value
        gender = ws.cell(r, 5).value
        if not name or not str(name).strip():
            continue
        
        name_str = str(name).strip()
        cls_str = str(cls).strip() if cls is not None else ''
        seat_str = str(seat).strip() if seat is not None else ''
        gender_str = str(gender).strip() if gender is not None else ''
        
        # 排除已轉學學生：702班4號 張芸瑄 (國樂社)
        if name_str == '張芸瑄' and cls_str in ['702', '102'] and seat_str == '4':
            print(f"  [排除轉學生] 702班4號 張芸瑄 已成功自 {disp_name} 移除！")
            continue
        
        # Check gifted status
        # 201陳揚宗跟204陳紅妘是資優鑑定生不用上第7節註記上去，不用出席
        is_gifted = False
        special_tag = ''
        if (name_str == '陳揚宗' and cls_str in ['201', '801']) or (name_str == '陳紅妘' and cls_str in ['204', '804']):
            is_gifted = True
            special_tag = '資優生(第7節免出席)'

        role = ''
        for idx, off in enumerate(officers):
            match_by_name = (off.get('name') and off.get('name') == name_str)
            match_by_seat = (off.get('class') == cls_str and off.get('seat') == seat_str and not off.get('name'))
            if match_by_name or match_by_seat:
                if idx == 0:
                    role = '社長'
                elif idx == 1:
                    role = '副社長'
                else:
                    role = '幹部'
                if not off.get('name'):
                    off['name'] = name_str
                break
                
        # Parse initial attendance from original excel columns
        init_attendance = {}
        curr_dates = sept_dates if sname == '工作表1' else tuesday_dates[:5]
        for c_idx, d_str in enumerate(curr_dates):
            col = 6 + c_idx * 3
            p7 = ws.cell(r, col).value
            p8 = ws.cell(r, col + 1).value
            note = ws.cell(r, col + 2).value
            
            if is_gifted:
                p7_val = '免'
                p8_val = 'O'
                note_val = '資優鑑定生不用上第7節，不用出席'
            else:
                p7_val = 'O' if (p7 is None or not str(p7).strip()) else ('O' if str(p7).strip() == 'O' else 'X')
                p8_val = 'O' if (p8 is None or not str(p8).strip()) else ('O' if str(p8).strip() == 'O' else 'X')
                note_val = str(note).strip() if note is not None and str(note).strip() else ''

            init_attendance[d_str] = {
                'p7': p7_val,
                'p8': p8_val,
                'note': note_val
            }
            
        students.append({
            'num': len(students) + 1,
            'class': cls_str,
            'seat': seat_str,
            'name': name_str,
            'gender': gender_str,
            'role': role,
            'isGifted': is_gifted,
            'noPeriod8': False,
            'specialTag': special_tag,
            'attendance': init_attendance
        })
        
    club_obj = {
        'id': cid,
        'originalSheet': sname,
        'name': disp_name,
        'teacher': teacher,
        'location': location,
        'fee': fee,
        'timeInfo': time_info,
        'officers': [o for o in officers if o.get('name') or o.get('seat')],
        'studentCount': len(students),
        'students': students,
        'activeDates': sept_dates if sname == '工作表1' else tuesday_dates
    }
    clubs.append(club_obj)

def student_sort_key(s):
    cls_str = str(s.get('class', '')).strip()
    seat_str = str(s.get('seat', '')).strip()
    m = re.match(r'^([123789])(\d{2})$', cls_str)
    if m:
        g = int(m.group(1))
        if g <= 3:
            g += 6
        c = int(m.group(2))
    else:
        g = 99
        c = 99
    try:
        st = int(seat_str)
    except:
        st = 999
    return (g, c, st)

# 處理學生異動：
# 104班4號陳意蟬/陳意涵 改為 104班4號陳意函，並自 程式設計社 移至 國樂社
prog_club = next((c for c in clubs if c['id'] == 'prog'), None)
orch_club = next((c for c in clubs if c['id'] == 'chinese_orch'), None)

if prog_club and orch_club:
    chen = None
    new_prog_students = []
    for s in prog_club['students']:
        if s['name'] in ['陳意蟬', '陳意涵', '陳意函'] and s['class'] in ['704', '104'] and str(s['seat']) == '4':
            chen = s
            chen['name'] = '陳意函'
        else:
            new_prog_students.append(s)
    prog_club['students'] = new_prog_students
    prog_club['students'].sort(key=student_sort_key)
    prog_club['studentCount'] = len(prog_club['students'])
    for idx, s in enumerate(prog_club['students']):
        s['num'] = idx + 1

    if chen:
        orch_club['students'].append(chen)
        orch_club['students'].sort(key=student_sort_key)
        orch_club['studentCount'] = len(orch_club['students'])
        for idx, s in enumerate(orch_club['students']):
            s['num'] = idx + 1
        print("  [學生移社] 704班4號 陳意函 已自程式設計社移轉至國樂社，兩社已依年、班、座號重新排序！")

# 2026-12-02 社團與名單異動處理（排除 1202.xlsx 群組誤覆寫異常，僅套用確認異動）
def resort_club(club):
    club['students'].sort(key=student_sort_key)
    club['studentCount'] = len(club['students'])
    for idx, s in enumerate(club['students']):
        s['num'] = idx + 1

def pop_student(club, name, cls_candidates=None, seat=None):
    for idx, s in enumerate(club['students']):
        if s['name'] == name:
            if cls_candidates and s['class'] not in cls_candidates:
                continue
            if seat is not None and str(s['seat']) != str(seat):
                continue
            return club['students'].pop(idx)
    return None

pickle_club = next((c for c in clubs if c['id'] == 'pickleball'), None)
media_club = next((c for c in clubs if c['id'] == 'media'), None)
tug_club = next((c for c in clubs if c['id'] == 'tugofwar'), None)
harm_club = next((c for c in clubs if c['id'] == 'harmonica'), None)

# 1. 匹克球社：移出 張俊帆(804-19)、林祺勝(805-29)；新增 高彩綾(802-26)
lin_qisheng = None
if pickle_club:
    pop_student(pickle_club, '張俊帆', ['804', '204'], '19')
    lin_qisheng = pop_student(pickle_club, '林祺勝', ['805', '205'], '29')
    if not any(s['name'] == '高彩綾' and s['class'] in ['802', '202'] for s in pickle_club['students']):
        init_att = {d: {'p7': 'O', 'p8': 'O', 'note': ''} for d in tuesday_dates[:5]}
        pickle_club['students'].append({
            'num': 0,
            'class': '802',
            'seat': '26',
            'name': '高彩綾',
            'gender': '女',
            'role': '',
            'isGifted': False,
            'noPeriod8': False,
            'specialTag': '',
            'attendance': init_att
        })
    resort_club(pickle_club)
    print("  [12/02異動] 匹克球社：移出 張俊帆、林祺勝，新增 802班26號 高彩綾")

# 2. 自媒體創意社：移出 沈芳愉(803-29)
shen_fangyu = None
if media_club:
    shen_fangyu = pop_student(media_club, '沈芳愉', ['803', '203'], '29')
    resort_club(media_club)
    print("  [12/02異動] 自媒體創意社：移出 803班29號 沈芳愉")

# 3. 拔河社：轉入 沈芳愉(803-29)、林祺勝(805-29)
if tug_club:
    if shen_fangyu and not any(s['name'] == '沈芳愉' for s in tug_club['students']):
        tug_club['students'].append(shen_fangyu)
    if lin_qisheng and not any(s['name'] == '林祺勝' for s in tug_club['students']):
        tug_club['students'].append(lin_qisheng)
    resort_club(tug_club)
    print("  [12/02異動] 拔河社：轉入 803班29號 沈芳愉、805班29號 林祺勝")

# 4. 口琴社：彭奕菲->彭翊菲、303-23彭交璇->303-12彭奕璇、移出 張以寗(309-7)
if harm_club:
    pop_student(harm_club, '張以寗', ['309', '909'], '7')
    for s in harm_club['students']:
        if s['name'] == '彭奕菲' and s['class'] in ['203', '803'] and str(s['seat']) == '12':
            s['name'] = '彭翊菲'
        elif s['name'] == '彭交璇' and s['class'] in ['303', '903']:
            s['seat'] = '12'
            s['name'] = '彭奕璇'
    resort_club(harm_club)
    print("  [12/02異動] 口琴社：更正 彭翊菲、303-12 彭奕璇，移出 309-7 張以寗")

# 同步更正 國樂團(集訓/校隊) 內的 彭奕菲 -> 彭翊菲
orch_band_club = next((c for c in clubs if c['id'] == 'orch_band'), None)
if orch_band_club:
    for s in orch_band_club['students']:
        if s['name'] == '彭奕菲' and s['class'] in ['203', '803']:
            s['name'] = '彭翊菲'

# 2026-12-03 社團整併：移除舊口琴社，將「國樂團(集訓/校隊)」改為「口琴社」(5位社員、鄭詠慧、靜思當教室)
clubs = [c for c in clubs if c['id'] != 'harmonica']
if orch_band_club:
    orch_band_club['id'] = 'harmonica'
    orch_band_club['name'] = '口琴社'
    orch_band_club['teacher'] = '鄭詠慧'
    orch_band_club['location'] = '靜思當教室'
    orch_band_club['activeDates'] = tuesday_dates
    print("  [12/03社團整併] 移除舊口琴社，將「國樂團(集訓/校隊)」改為「口琴社」（5位社員，教師：鄭詠慧，地點：靜思當教室）")

# 2026-12-10 新增學生至魔術氣球社（序號 22：702班23號 吳O瑜 女）
magic_club = next((c for c in clubs if c['id'] == 'magic'), None)
if magic_club and not any(s['class'] == '702' and str(s['seat']) == '23' for s in magic_club['students']):
    init_att = {d: {'p7': 'O', 'p8': 'O', 'note': ''} for d in tuesday_dates[:5]}
    magic_club['students'].append({
        'num': len(magic_club['students']) + 1,
        'class': '702',
        'seat': '23',
        'name': '吳O瑜',
        'gender': '女',
        'role': '',
        'isGifted': False,
        'noPeriod8': False,
        'specialTag': '',
        'attendance': init_att
    })
    magic_club['studentCount'] = len(magic_club['students'])
    print("  [12/10新增社員] 魔術氣球社新增序號 22：702班23號 吳O瑜 (女)")

# 2026-12-14 轉社異動：704班 7/8/9號 (楊O羽、廖O璇、鄭O彣) 由舞蹈社轉至國樂社，保留所有設定與出缺席紀錄
dance_club = next((c for c in clubs if c['id'] == 'dance'), None)
if dance_club and orch_club:
    moved_1214 = []
    for target_seat in ['7', '8', '9']:
        for idx, s in enumerate(dance_club['students']):
            if s['class'] in ['704', '104'] and str(s['seat']) == target_seat:
                moved_1214.append(dance_club['students'].pop(idx))
                break
    for s in moved_1214:
        if not any(x['class'] == s['class'] and str(x['seat']) == str(s['seat']) for x in orch_club['students']):
            orch_club['students'].append(s)
    resort_club(dance_club)
    resort_club(orch_club)
    if moved_1214:
        print(f"  [12/14轉社異動] 已將 {len(moved_1214)} 位學生（704班 7,8,9號）自舞蹈社轉移至國樂社並重新排序！")

# 2026-12-16 座號更正：自媒體創意社 805班 陳O庭 座號由 29 更正為 25
if media_club:
    for s in media_club['students']:
        if s['class'] in ['805', '205'] and str(s['seat']) == '29' and s['name'] in ['陳樂庭', '陳O庭']:
            s['seat'] = '25'
            resort_club(media_club)
            print("  [12/16座號更正] 自媒體創意社 805班 陳O庭 座號由 29 更正為 25 並重新排序！")
            break

# 5. 標記未上第 8 節輔導課之一二年級學生（依據 115投中一二年級輔導課名單.xlsx 反推，並排除 12/03 確認有上第 8 節之學生）
wb_tutor = openpyxl.load_workbook('115投中一二年級輔導課名單.xlsx', data_only=True)
ws_tutor = wb_tutor['一二年級總表']
tutor_keys = set()
for r in range(2, ws_tutor.max_row + 1):
    t_cls = str(ws_tutor.cell(r, 2).value or '').strip()
    t_name = str(ws_tutor.cell(r, 6).value or '').strip()
    if t_cls and t_name:
        tutor_keys.add((t_cls, t_name))

confirmed_has_p8 = {'陳紅妘', '廖豈芳', '詹瑜彤', '曹祥珉'}

no_p8_count = 0
for c in clubs:
    for s in c['students']:
        cls_s = str(s['class']).strip()
        if cls_s and cls_s[0] in ['1', '2', '7', '8']:
            norm_cls = ('7' + cls_s[1:]) if cls_s[0] == '1' else (('8' + cls_s[1:]) if cls_s[0] == '2' else cls_s)
            if (norm_cls, s['name'].strip()) not in tutor_keys and s['name'].strip() not in confirmed_has_p8:
                s['noPeriod8'] = True
                no_p8_count += 1
                if s.get('isGifted'):
                    s['specialTag'] = '資優生(第7節免出席) / 第8節未上'
                else:
                    s['specialTag'] = '第8節未上(無輔導課)'
                for d_str, att in s['attendance'].items():
                    att['p8'] = '/'
                    if s.get('isGifted'):
                        att['note'] = '資優鑑定生不用上第7節，不用出席；未上第8節輔導課'
                    elif not att.get('note'):
                        att['note'] = '未上第8節輔導課'

print(f"  [第8節輔導課註記] 共標記 {no_p8_count} 筆未上第8節學生（第8節設為 '/' 斜線）")

# 6. 同步 D:\antigravity\1151202投中第8節\社團缺席名單.xlsx 之缺席紀錄（以年班座號姓名為索引）
import os
absent_xlsx_path = r"D:\antigravity\1151202投中第8節\社團缺席名單.xlsx"
if os.path.exists(absent_xlsx_path):
    wb_abs = openpyxl.load_workbook(absent_xlsx_path, data_only=True)
    ws_abs = wb_abs['社團缺席名單']
    date_map = {
        '11/10': '2026-11-10',
        '11/17': '2026-11-17',
        '11/24': '2026-11-24',
        '12/1': '2026-12-01',
    }
    stu_idx = {}
    for c in clubs:
        for s in c['students']:
            cls_k = str(s['class']).strip()
            seat_k = str(int(s['seat'])) if str(s['seat']).isdigit() else str(s['seat']).strip()
            stu_idx[(cls_k, seat_k, s['name'].strip())] = s

    abs_synced = 0
    for r in range(2, ws_abs.max_row + 1):
        yr = str(ws_abs.cell(r, 1).value or '').strip()
        cls2 = str(ws_abs.cell(r, 2).value or '').strip().zfill(2)
        cls_k = yr + cls2
        seat_val = ws_abs.cell(r, 3).value
        seat_k = str(int(seat_val)) if seat_val is not None else ''
        raw_name = str(ws_abs.cell(r, 4).value or '').strip()
        name_k = re.sub(r'\[.*?\]', '', raw_name).strip()
        d_raw = str(ws_abs.cell(r, 5).value or '').strip()
        d_iso = date_map.get(d_raw)
        p7_val = str(ws_abs.cell(r, 6).value or '').strip()
        p8_val = str(ws_abs.cell(r, 7).value or '').strip()
        note_val = str(ws_abs.cell(r, 9).value or '').strip()

        s = stu_idx.get((cls_k, seat_k, name_k))
        if s and d_iso:
            if d_iso not in s['attendance']:
                s['attendance'][d_iso] = {
                    'p7': '免' if s.get('isGifted') else 'O',
                    'p8': '/' if s.get('noPeriod8') else 'O',
                    'note': '資優鑑定生不用上第7節，不用出席' if s.get('isGifted') else ''
                }
            s['attendance'][d_iso]['p7'] = '免' if s.get('isGifted') else p7_val
            s['attendance'][d_iso]['p8'] = '/' if s.get('noPeriod8') else p8_val
            if note_val:
                s['attendance'][d_iso]['note'] = note_val
            abs_synced += 1
    print(f"  [缺席名單同步] 已依年班座號姓名索引同步 {abs_synced} 筆缺席紀錄！")

# 7. 個資隱私保護：將所有學生姓名的第二個字以 'O' 代替
def mask_student_name(name):
    name = str(name or '').strip()
    if len(name) >= 2:
        return name[0] + 'O' + name[2:]
    return name

for c in clubs:
    for off in c.get('officers', []):
        if off.get('name'):
            off['name'] = mask_student_name(off['name'])
    for s in c['students']:
        s['name'] = mask_student_name(s['name'])
print("  [隱私保護] 已將全校學生及幹部姓名第二個字遮罩為 'O'")

output_data = {
    'school': '南投縣立南投國民中學',
    'academicYear': '115學年度',
    'semester': '第一學期',
    'updatedAt': '2026-12-16',
    'tuesdayDates': tuesday_dates,
    'clubs': clubs
}

with open('data/clubs_data.json', 'w', encoding='utf-8') as f:
    json.dump(output_data, f, ensure_ascii=False, indent=2)

with open('js/initial_data.js', 'w', encoding='utf-8') as f:
    f.write('const INITIAL_CLUBS_DATA = ')
    json.dump(output_data, f, ensure_ascii=False, indent=2)
    f.write(';\n')

print('Successfully updated data/clubs_data.json and js/initial_data.js!')
total_students = sum(c['studentCount'] for c in clubs)
print(f'Total clubs: {len(clubs)}, Total students: {total_students}')
for c in clubs:
    for s in c['students']:
        if s.get('isGifted'):
            print(f"  [資優生註記] {c['name']} - {s['class']}班{s['seat']}號 {s['name']} - 備註: {s['attendance'][tuesday_dates[0]]['note']}")

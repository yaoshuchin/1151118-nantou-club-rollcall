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
# 104班4號陳意蟬 改為 104班4號陳意涵，並自 程式設計社 移至 國樂社
prog_club = next((c for c in clubs if c['id'] == 'prog'), None)
orch_club = next((c for c in clubs if c['id'] == 'chinese_orch'), None)

if prog_club and orch_club:
    chen = None
    new_prog_students = []
    for s in prog_club['students']:
        if s['name'] in ['陳意蟬', '陳意涵'] and s['class'] in ['704', '104'] and str(s['seat']) == '4':
            chen = s
            chen['name'] = '陳意涵'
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
        print("  [學生移社] 704班4號 陳意涵 已自程式設計社移轉至國樂社，兩社已依年、班、座號重新排序！")

output_data = {
    'school': '南投縣立南投國民中學',
    'academicYear': '115學年度',
    'semester': '第一學期',
    'updatedAt': '2026-11-27',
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

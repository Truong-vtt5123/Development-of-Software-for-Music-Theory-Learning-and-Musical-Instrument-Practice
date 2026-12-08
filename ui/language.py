from PySide6.QtCore import QSettings

ENGLISH = dict(line.split('|', 1) for line in """
Cài đặt|Settings
Ngôn ngữ giao diện|Interface language
Áp dụng và mở lại|Apply and reopen
Ngôn ngữ đã lưu. Mở lại ứng dụng để áp dụng.|Language saved. Reopen the app to apply it.
Học nhạc lý|Music Theory
Thư viện bài hát|Song Library
Thiết bị và ghi âm|Devices and Recording
Organ điện tử|Electronic Organ
Đại phong cầm|Pipe Organ
Piano điện|Electric Piano
Đàn nhị|Dan Nhi
Đàn nguyệt|Moon Lute
Đàn tranh|Dan Tranh
Đàn bầu|Dan Bau
Sáo flute|Concert Flute
Harmonica Đô|C Harmonica
Bộ trống|Drum Kit
Dây|String
Dây buông|Open Strings
Chơi tự do|Free Play
Học bài hát|Learn a Song
Mẫu guitar đi kèm|Bundled Guitar Sounds
Cổ điển|Classical
Tự gảy hợp âm|Auto-strum Chords
Bấm ngăn để phát|Play When Fretting
Quạt nhanh|Fast Strum
Quạt đều|Even Strum
Rải dây|Arpeggio
Quạt xuống|Downstroke
Quạt lên|Upstroke
Hợp âm tiếp|Next Chord
Bài luyện|Exercise
Bản nhạc|Score
Phím tắt|Shortcuts
Chọn nốt trên dây rồi giữ và kéo chuột để kéo vĩ.|Choose a position on the string, then hold and drag to bow.
Bản nhạc:|Song
Âm sắc Piano:|Piano Voice
Mẫu piano Kawai đi kèm|Bundled Kawai Piano Samples
Tốc độ:|Speed
Nhập MIDI|Import MIDI
Nhập MIDI...|Import MIDI…
Nhập MIDI…|Import MIDI…
Nhập bài luyện MIDI|Import Exercise MIDI
Không nhập được MIDI|Could Not Import MIDI
Khuông nhạc|Staff Notation
Piano roll|Piano Roll
Nghe mẫu|Play Demo
Luyện từng bước|Step Practice
Luyện từng nốt|Note-by-note Practice
Tạm dừng|Pause
Tiếp tục|Resume
Dừng|Stop
Gõ đúng nhịp|Timing Practice
Tốc độ|Speed
Đang nghe mẫu|Playing Demo
Đã nghe hết bài.|Demo Complete.
Chuẩn bị · nghe 4 nhịp đếm vào|Get ready · four-beat count-in
Nhịp luyện|Practice Beat
Bật nhịp|Start Beat
Tắt nhịp|Stop Beat
Đệm C · Am · F · G|Backing C · Am · F · G
Luyện dây buông|Open String Exercise
Luyện nốt từ thấp lên cao|Ascending Note Exercise
Nhịp cơ bản · 4/4|Basic Beat · 4/4
Nhịp móc đơn · 4/4|Eighth-note Beat · 4/4
Tên nốt|Note Names
Chọn vị trí rồi kéo vĩ|Select a position, then move the bow
Kéo vĩ|Bow
Chọn nốt rồi giữ nút hơi|Select a note, then hold Breath
Hơi|Breath
Van|Valve
Van mở|Open valves
Nốt viết|Written note
Chỉnh van theo tổ hợp đang hiển thị rồi thử lại.|Set the displayed valve combination and try again.
Giữa · bass|Center · bass
Mép · slap|Edge · slap
Góc · tap|Corner · tap
Hi-hat kín|Closed Hi-hat
Hi-hat mở|Open Hi-hat
Nhập bài hát|Import Song
Đổi tên…|Rename…
Xóa khỏi thư viện…|Remove from Library…
Mở bằng Piano|Open in Piano
Thư viện bài hát MIDI|MIDI Song Library
Làm mới|Refresh
Mở trong Piano|Open in Piano
Mở trong Guitar|Open in Guitar
Lưu MIDI...|Save MIDI…
""".strip().splitlines())
PREFIXES = {
    'Xin chào, ': 'Hello, ', 'Nốt cần chơi · ': 'Play · ',
    'Chưa đúng · ': 'Try again · ', 'Hoàn thành · Chính xác ': 'Complete · Accuracy ',
    'Đúng nhịp · ': 'On beat · ', 'Sai hoặc bỏ lỡ · ': 'Wrong or missed · ',
    'Đúng nhịp ': 'On beat ', ' · Chính xác ': ' · Accuracy ',
    'Dây ': 'String ', ' thổi': ' blow', ' hút hạ hơi': ' draw bend', ' hút': ' draw',
    'Tiếp theo: ': 'Next: ', 'Đang chơi mẫu...': 'Playing demo…', 'Nhịp đang ghi ': 'Recording ',
    'Gảy theo miếng gảy vàng · ': 'Follow the gold pick marker · ', ', ngăn ': ', fret ',

}
ENGLISH.update(line.split('|', 1) for line in """
Dùng bàn phím để tập giai điệu hoặc hợp âm. Nhịp luyện có phần đệm riêng.|Play melodies and chords on the keyboard. An optional backing track is available.
Tập giai điệu trên bàn phím mô phỏng một tầng phím.|Play melodies on one virtual organ manual.
Tập giai điệu và hợp âm với âm sắc piano điện.|Practise melodies and chords with the electric piano.
Mô phỏng dãy phím giai điệu tay phải.|Play the accordion's right-hand keyboard.
Tập giai điệu và hợp âm với âm sắc tổng hợp.|Play melodies and chords with the synthesizer.
Dây buông G3–D4–A4–E5. Mỗi ô bên phải là một nửa cung cao hơn trên cùng dây.|Open strings G3–D4–A4–E5. Each position to the right raises the pitch by a semitone.
Dây buông C3–G3–D4–A4. Tập nhận biết cao độ trên từng dây.|Open strings C3–G3–D4–A4. Practise the pitches on each string.
Dây buông C2–G2–D3–A3. Tập từ dây buông lên từng nửa cung.|Open strings C2–G2–D3–A3. Start on each open string and move up by semitones.
Dây buông E1–A1–D2–G2 theo cao độ thực phát.|Open strings E1–A1–D2–G2 at sounding pitch.
Mô phỏng hai dây cách nhau một quãng năm, chọn Rê4–La4 cho bài luyện.|Practise on two strings tuned a fifth apart, D4 and A4.
Ukulele lên dây high-G. Dây 4–1 lần lượt là G4–C4–E4–A4.|High-G tuning. Strings 4–1 are G4–C4–E4–A4.
Bốn hàng biểu thị bốn cặp dây G–D–A–E. Cột 0 là dây buông.|The four rows represent the G–D–A–E string pairs. Column 0 is the open string.
Lên dây open G. Dây 5 ngắn, mô phỏng bằng nốt buông G4.|Open G tuning. The short fifth string is played as an open G4.
Hai dây ảo lên theo quãng năm Đô4–Sol4, dùng để tập cao độ.|Two virtual strings tuned a fifth apart, C4–G4.
Dây ảo theo gam Đô trưởng, từ thấp đến cao.|Virtual strings in C major, from low to high.
Mô phỏng dây buông theo một cách lên dây ngũ cung Đô–Rê–Fa–Sol–La.|Virtual open strings in a C–D–F–G–A pentatonic tuning.
Bảng tập các cao độ trong gam Đô. Âm ảo mô phỏng độ ngân và rung của dây.|Practise the notes of C major with a sustained, vibrating string sound.
Tập nghe cao độ trong quãng Đô5–Mi6 của sáo recorder soprano.|Practise listening to pitches in the recorder range C5–E6.
Chọn nốt để tập giai điệu và nhận biết cao độ.|Select a note to practise melodies and pitch recognition.
Tên nốt trên bảng là cao độ nghe được.|The board shows sounding pitches.
Bảng cao độ thực để luyện giai điệu và nhận biết nốt.|Practise melodies and note recognition at sounding pitch.
Bảng cao độ thực trong một quãng luyện cơ bản.|The board shows sounding pitches in a basic practice range.
Mỗi nút ghi số lỗ và chiều hơi. Bảng dùng các nốt tự nhiên của harmonica Đô.|Each button shows the hole number and breath direction on a C harmonica.
Bấm các thanh theo thứ tự cao độ. Các thanh thăng ở hàng trên.|Strike the bars in pitch order. Sharps are on the upper row.
Tập giai điệu trên các thanh ảo có âm ngân.|Practise melodies on ringing bars.
Các thanh kim loại ảo, hiển thị theo cao độ thực phát.|Virtual metal bars labelled with sounding pitches.
Tập kick và hi-hat trước, rồi thêm snare. Nhập MIDI lấy các tiếng trống từ kênh 10.|Start with the kick and hi-hat, then add the snare. Import drum hits from MIDI channel 10.
Ba vùng gõ ảo gồm giữa mặt trống, mép trên và góc.|Strike the virtual cajón in the center, at the upper edge, or in a corner.
Chọn hợp âm hoặc bấm ngăn. Gảy từng dây hay kéo chuột qua các dây trên thân đàn.|Choose a chord or fret strings. Pluck a string or drag across the strings to strum.
Bass E–A–D–G · Chọn ngăn rồi gảy từng dây trên thân đàn hoặc dùng các phím số.|Bass E–A–D–G. Choose a fret, then pluck a string or use a number key.
Chọn hợp âm hoặc bấm ngăn trên cần đàn. Bấm một dây, hoặc giữ chuột và kéo qua các dây trên thân đàn để gảy.|Choose a chord or fret a note. Click a string or drag across the body to strum.
Piano Studio · 88 phím|Piano Studio · 88 keys
Hiển thị bản nhạc:|Score View
Khuông nhạc · khóa Sol / Fa|Staff Notation · Treble and Bass
Piano Roll · cao độ / thời gian|Piano Roll · Pitch and Time
Vàng · Nốt cần đánh     Xanh · Phím đang phát|Yellow · Target Note     Blue · Active Key
Chọn bản nhạc rồi nhấn Nghe mẫu hoặc Luyện từng nốt.|Choose a song, then play the demo or start note practice.
Đã chơi mẫu xong. Chọn Luyện từng nốt để tập.|Demo complete. Start note practice to try it.
Hãy nhấn phím màu vàng để bắt đầu.|Press a yellow key to begin.
""".strip().splitlines())

def preferences():
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                     'MusicLearningStudio', 'MusicLearningStudio')

def language():
    return preferences().value('language', 'vi')

def tr(text):
    if language() != 'en':
        return text
    if text in ENGLISH:
        return ENGLISH[text]
    for source, target in PREFIXES.items():
        text = text.replace(source, target)
    return text

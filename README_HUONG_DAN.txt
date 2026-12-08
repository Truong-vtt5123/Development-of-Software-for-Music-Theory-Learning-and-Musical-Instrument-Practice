PIANO LEARNING MODE - TICH HOP VAO MusicLearningSoftware

1. Sao luu cac file hien tai, nhat la ui/virtual_piano_page.py.
2. Giai nen goi patch vao thu muc goc D:\tool\MusicLearningSoftware,
   giu dung cau truc core/ va ui/.
3. Cai mido (them vao requirements.txt neu muon):
   python -m pip install "mido>=1.3,<2"
4. Chay tu thu muc goc: python main.py
5. Chon trang Virtual Piano, chon bai co san hoac nhan 'Nhap MIDI...'.
6. 'Nghe mau' tu phat nhac; 'Luyen tung not' doi ban danh dung.
7. Phim mau vang la not can danh; phim xanh la not dang phat.
8. Ket qua chi duoc luu khi hoan thanh bai tap, qua ham Database.save_practice_session.

LUU Y:
- Chi doc MIDI type 0 va 1; bo qua kenh trong (MIDI channel 10).
- Chua ho tro pedal sustain, pitch bend, thay doi nhac cu, hay nhan not tu micro/MIDI keyboard.
- Tinh dung/sai theo cao do, khong cham diem do chinh xac thoi gian.
- PianoEngine hien tai tong hop am thanh dai 2 giay, khong tat tung not theo MIDI note_off.
- MIDI phuc tap co the co nhieu not dong thoi va gioi han kenh phat Pygame.
- Neu am thanh bi cham khi phat MIDI, can nang cap engine de tien xu ly/cache am thanh.

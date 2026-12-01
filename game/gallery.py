# Positions sit just in front of the fixtures in the gallery background.
FLASHLIGHT = 'Flashlight'
GALLERY_ARRIVAL = (132, 112)
FLASHLIGHT_MOUNT = (128, 152)
FLASHLIGHT_RADIUS = 42
BATTERY_CAPACITY = 90.0
BATTERY_LOW = 20.0
BATTERY_SWAP_HOLD = 0.5
SPARE_BATTERY = 'Spare battery'
BATTERY_DESK = (490, 163, 537, 192)
BATTERY_DRAWER = (487, 176)
BATTERY_DESK_RADIUS = 36
PARTITION_CONTROL = (345, 253)
PARTITION_WALLS = ((370, 202, 398, 302), (456, 202, 484, 302), (414, 300, 442, 400))
PARTITION_LABELS = ('통로 차단', '엄폐가 남는 우회로', '짧고 노출된 통로')
GUIDE_POINT = (212, 145)
LOCATION_POINT = (235, 450)
PRINT_LIST_POINT = (593, 442)
PRINT_LIST_KEY = 'gallery_print_list'
PHOTO_CASE = (572, 124)
PHOTO_CASE_RADIUS = 48

LOCATION_NUMBER = '2'
PRINT_NUMBERS = ((16, '31'), (17, '35'), (18, '46'), (19, '52'))
VISIT_DAY = 18
PRINT_LABELS = tuple(f'{day}일  ·  원본 {number}번' for day, number in PRINT_NUMBERS)
GALLERY_CODE = LOCATION_NUMBER + dict(PRINT_NUMBERS)[VISIT_DAY]
GALLERY_PHOTO = 'Gallery photo'
GALLERY_PHOTO_NOTE = (
    f'10월 {VISIT_DAY}일에 찍은 사진이야. 저기, 전시대 옆에 내 동생이 있어. 여기까진 왔었구나.'
)

GALLERY_INSPECTIONS = (
    (GUIDE_POINT, 'gallery_guide', '계단 안내판',
     f'10월 {VISIT_DAY + 1}일 안내. 방문 기념사진 원본은 갤러리 보관함에서 찾아가세요. '
     '동생이 별장에 온 건 어제였지. 위층에도 들렀다면 어제 찍은 사진에 있을지도 몰라.'),
    (LOCATION_POINT, 'gallery_location', '촬영 장소 표찰',
     f'목재 전시대 앞 · 촬영 장소 {LOCATION_NUMBER}번. 이 위치에서 방문객 기념사진을 찍는 모양이다.'),
    (PRINT_LIST_POINT, PRINT_LIST_KEY, '날짜별 인화 목록',
     '10월 촬영분\n' + '      '.join(PRINT_LABELS[:2]) + '\n' + '      '.join(PRINT_LABELS[2:])),
)

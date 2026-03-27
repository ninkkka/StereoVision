import cv2
import numpy as np
import glob
import os
from colorama import Fore, Style
import open3d as o3d

# === ПАРАМЕТРЫ ===
chessboard_size = (7, 11)  
square_size = 1.0  
base_dir = 'C:/Users/admin/Desktop/diploma/stereo/data/imgs'
dir_3d = 'C:/Users/admin/Desktop/diploma/stereo/data/imgs/teddy'

# === СОЗДАЕМ 3D-ШАБЛОН ДОСКИ ===
def prepare_object_points():
    objp = np.zeros((chessboard_size[0]*chessboard_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:chessboard_size[0], 0:chessboard_size[1]].T.reshape(-1, 2)
    return objp * square_size

# === ПОИСК УГЛОВ ===
def detect_corners(img_dir):
    objp = prepare_object_points()
    objpoints, imgpoints = [], []
    # objpoints, imgpoints, good_files = [], [], []
    image_size = None

    images = glob.glob(os.path.join(img_dir, '*.png'))

    for fname in images:
        img = cv2.imread(fname)
        if img is None:
            print(f"{Fore.YELLOW}⚠️ Не удалось загрузить {fname}{Style.RESET_ALL}")
            continue

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        ret, corners = cv2.findChessboardCorners(gray, chessboard_size, None)

        if ret:
            if image_size is None:
                image_size = gray.shape[::-1]
            objpoints.append(objp) # Добавляем 3D точки доски

            corners2 = cv2.cornerSubPix(
                gray, 
                corners, 
                (11, 11), (-1, -1),
                criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            )
            imgpoints.append(corners2) # Добавляем 2D координаты на изображении
            # good_files.append(fname)

            #cv2.drawChessboardCorners(img, chessboard_size, corners2, ret)
            #cv2.imshow('Corners', img)
            #cv2.waitKey(100)

        else:
            print(f"{Fore.RED}❌ Углы не найдены: {fname}{Style.RESET_ALL}")

    #cv2.destroyAllWindows()

    return objpoints, imgpoints, image_size #, good_files
        
# === ОСНОВНОЙ КОД ===
def calibrate_camera(name, img_dir):
    # Функция detect_corners возвращает 4 значения, которые распаковываем в переменные:
    # objpoints, imgpoints, image_size, good_files = detect_corners(img_dir)
    objpoints, imgpoints, image_size = detect_corners(img_dir)
    # │          │           │           
    # │          │           │       
    # │          │           └─────────────── размер изображений (ширина, высота)
    # │          └─────────────────────────── 2D координаты углов шахматной доски НА ИЗОБРАЖЕНИЯХ (пиксели)
    # └────────────────────────────────────── 3D координаты углов шахматной доски В РЕАЛЬНОМ МИРЕ (мм, см)
    
    if not objpoints:
        raise RuntimeError(f"Нет углов для калибровки {name}-камеры!")
    
    ret, k_matrix, dist, rvecs, tvecs = cv2.calibrateCamera(
        objpoints, imgpoints, image_size, None, None
    )

    print(f"{Fore.RED}{'='*55}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'='*20} {name.upper()} КАМЕРА {'='*20}{Style.RESET_ALL}")
    print(f"{Fore.RED}{'='*55}{Style.RESET_ALL}")
    print()

    print(f"{Fore.CYAN}RET: {Style.RESET_ALL}")
    print(ret,"\n")

    print(f"{Fore.CYAN}Матрица K:{Style.RESET_ALL}")
    print(np.array2string(k_matrix, formatter={'float_kind':lambda x: f"{x:10.4f}"}))
    print()

    print(f"{Fore.CYAN}DIST: {Style.RESET_ALL}")
    print(dist,"\n")

    for i, (rvec, tvec) in enumerate(zip(rvecs, tvecs)):
        print(f"{Fore.YELLOW}{'='*23} КАДР {i+1} {'='*23}{Style.RESET_ALL}")
        R, _ = cv2.Rodrigues(rvec)
        
        print(f"{Fore.BLUE}{'='*17} МАТРИЦА ВРАЩЕНИЯ R {'='*17}{Style.RESET_ALL}")
        print(np.array2string(R, formatter={'float_kind':lambda x: f"{x:10.4f}"}))
        print(f"{Fore.MAGENTA}{'='*17} ВЕКТОР ПЕРЕМЕЩЕНИЯ t {'='*17}{Style.RESET_ALL}")
        print(np.array2string(tvec, formatter={'float_kind':lambda x: f"{x:10.4f}"}))
        print()

    return objpoints, imgpoints, image_size, k_matrix, dist


if __name__ == "__main__":
    # === КАЛИБРОВКА КАЖДОЙ КАМЕРЫ ===
    objpoints_l, imgpoints_l, img_size_l, k_matrix_l, dist_l = calibrate_camera("Левая", os.path.join(base_dir, 'l'))
    objpoints_r, imgpoints_r, img_size_r, k_matrix_r, dist_r = calibrate_camera("Правая", os.path.join(base_dir, 'r'))

    # === СТЕРЕОКАЛИБРОВКА ===
    print(f"\n{Fore.WHITE}{'='*20} СТЕРЕОКАЛИБРОВКА {'='*20}{Style.RESET_ALL}\n")
    stereocalib_criteria = (cv2.TERM_CRITERIA_MAX_ITER + cv2.TERM_CRITERIA_EPS, 100, 1e-5)

    ret, _, _, _, _, R, T, E, F = cv2.stereoCalibrate(
    objpoints_l, imgpoints_l, imgpoints_r,  
    k_matrix_l, dist_l, k_matrix_r, dist_r,            
    img_size_l,                                  
    criteria=stereocalib_criteria,
    flags=cv2.CALIB_FIX_INTRINSIC
)

    print(f"{Fore.BLUE}{'='*17} МАТРИЦА ВРАЩЕНИЯ R {'='*17}{Style.RESET_ALL}")
    print(np.array2string(R, formatter={'float_kind':lambda x: f"{x:10.4f}"}))

    print(f"{Fore.MAGENTA}{'='*17} ВЕКТОР ПЕРЕМЕЩЕНИЯ t {'='*17}{Style.RESET_ALL}")
    print(np.array2string(T, formatter={'float_kind':lambda x: f"{x:10.4f}"}))

    # ЭССЕНЦИАЛЬНАЯ МАТРИЦА E (Essential Matrix) - связывает нормализованные координаты точек на двух камерах
    # Содержит информацию только о внешней геометрии (вращение R и смещение T между камерами)
    # Для соответствующих точек: x_leftᵀ × E × x_right = 0 (условие эпиполярного ограничения)
    # Используется для восстановления 3D структуры из нормализованных координат
    print(f"{Fore.CYAN}{'='*17} ЭССЕНЦИАЛЬНАЯ МАТРИЦА E {'='*17}{Style.RESET_ALL}")
    print(np.array2string(E, formatter={'float_kind':lambda x: f"{x:10.4f}"}))

    # ФУНДАМЕНТАЛЬНАЯ МАТРИЦА F (Fundamental Matrix) - связывает пиксельные координаты точек на двух изображениях
    # Учитывает внутренние параметры камер (матрицы K1, K2)
    # Для соответствующих точек: p_leftᵀ × F × p_right = 0 (условие эпиполярного ограничения в пикселях)
    # Определяет эпиполярные линии - сокращает поиск соответствий до 1D линии
    # Используется для поиска соответствий между изображениями
    print(f"{Fore.CYAN}{'='*17} ФУНДАМЕНТАЛЬНАЯ МАТРИЦА F {'='*17}{Style.RESET_ALL}")
    print(np.array2string(F, formatter={'float_kind':lambda x: f"{x:10.4f}"}))

    # === РЕКТИФИКАЦИЯ ===
    # - это процесс выравнивания двух изображений стереопары так, 
    # чтобы соответствующие точки находились на одной горизонтальной линии

    R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
    k_matrix_l, dist_l, k_matrix_r, dist_r, img_size_l, R, T, flags=0)

    print(f"\n{Fore.CYAN}Q (матрица для 3D реконструкции):{Style.RESET_ALL}")
    print(np.array2string(Q, formatter={'float_kind':lambda x: f"{x:10.4f}"}))

    # Матрица Q - это мост между 2D диспаритой и 3D координатами! 
    # Диспарита - это разница в координатах одной и той же точки на левом и правом изображениях.

    # === ДИСПАРИТИ И ОБЛАКО ТОЧЕК ===
    img_l = cv2.imread((os.path.join(dir_3d, 'l3.png')))
    img_r = cv2.imread((os.path.join(dir_3d, 'r3.png')))
    gray_l = cv2.cvtColor(img_l, cv2.COLOR_BGR2GRAY)
    gray_r = cv2.cvtColor(img_r, cv2.COLOR_BGR2GRAY)
    
    # Создание стереоматчера SGBM (Semi-Global Block Matching)
    # Алгоритм для поиска соответствий между левым и правым изображениями
    # stereo = cv2.StereoSGBM_create(numDisparities=16*6, blockSize=11)
    stereo = cv2.StereoSGBM_create(
        minDisparity=0,
        numDisparities=16*10,
        blockSize=15,
        uniquenessRatio=10,
        speckleWindowSize=100,
        speckleRange=32,
        disp12MaxDiff=5
    )

    # Вычисление карты диспариты - разницы координат соответствующих точек
    # Алгоритм для каждого пикселя левого изображения ищет соответствие в правом
    # Результат - 2D массив, где каждый элемент содержит значение диспариты
    disparity = stereo.compute(gray_l, gray_r).astype(np.float32) / 16.0

    # Преобразование карты диспариты в 3D координаты с помощью матрицы репроекции Q
    # Каждый пиксель (x, y) с диспаритой d превращается в 3D точку (X, Y, Z)
    # Формула: Z = (f * B) / d, где f - фокусное расстояние, B - базис (расстояние между камерами)
    points_3d = cv2.reprojectImageTo3D(disparity, Q)
    depth_map = points_3d[:, :, 2]

    mask = (disparity > 10) & (disparity < disparity.max() * 0.8)

    depth_visual = cv2.normalize(depth_map, None, 0, 255, cv2.NORM_MINMAX)
    depth_visual = np.uint8(depth_visual)

    depth_colored = cv2.applyColorMap(depth_visual, cv2.COLORMAP_JET)

    # Применяем маску к визуализации (черный цвет для невалидных областей)
    depth_colored[~mask] = 0
    
    # Сохраняем карту глубины в PNG
    cv2.imwrite('depth_map.png', depth_colored)
    cv2.imwrite('disparity_map.png', np.uint8(disparity * 255 / disparity.max()))

    os.system("xdg-open depth_map.png")
    
    # Статистика по глубине
    valid_depths = depth_map[mask]
    print(f"{Fore.CYAN}Статистика глубины:{Style.RESET_ALL}")
    print(f"Минимальная глубина: {valid_depths.min():.2f} ед.")
    print(f"Максимальная глубина: {valid_depths.max():.2f} ед.")
    print(f"Средняя глубина: {valid_depths.mean():.2f} ед.")
    print(f"Медианная глубина: {np.median(valid_depths):.2f} ед.")
    
    # Применяем маску к точкам
    valid_points = points_3d[mask]
    
    # Для цветов создаем соответствующую маску
    # Нужно убедиться, что маска имеет правильную форму для цветов
    if len(mask.shape) == 2:
        # Расширяем маску для 3 каналов цвета
        mask_3d = np.stack([mask]*3, axis=-1)
        valid_colors = img_l[mask_3d].reshape(-1, 3)
    else:
        valid_colors = img_l[mask]

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(valid_points)
    
    # Преобразуем цвета для Open3D (normalized RGB)
    colors_rgb = cv2.cvtColor(valid_colors.reshape(-1, 1, 3), cv2.COLOR_BGR2RGB).reshape(-1, 3)
    pcd.colors = o3d.utility.Vector3dVector(colors_rgb / 255.0)

    # Фильтрация
    pcd = pcd.voxel_down_sample(voxel_size=0.01)
    pcd, ind = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)

    o3d.io.write_point_cloud("color_pointcloud.ply", pcd)
    
    o3d.visualization.draw_geometries([pcd])
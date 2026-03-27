# Стереокалибровка камер и 3D реконструкция сцены с построением облака точек.

## Описание

Проект выполняет:
- Калибровку левой и правой камер с использованием шахматной доски
- Стереокалибровку для определения взаимного положения камер
- Построение карты диспариты (disparity map)
- 3D реконструкцию сцены и генерацию облака точек
- Визуализацию карты глубины

## Требования

### Аппаратные
- **ОС**: Linux (Ubuntu 20.04/22.04 рекомендуется)
- **Python**: 3.8 или выше
- **GPU**: Рекомендуется NVIDIA/AMD с поддержкой OpenGL 3.3+ (для визуализации Open3D)

### Программные зависимости
- OpenCV
- NumPy
- Open3D
- Colorama

## Установка

### 1. Клонируйте репозиторий

```bash
git clone https://github.com/your-username/stereo-calibration.git
cd stereo-calibration
```

### 2. Создайте и активируйте виртуальное окружение
```bash
python3 -m venv venv
source venv/bin/activate  # Для Linux/Mac
# или
# venv\Scripts\activate  # Для Windows
```

### 3. Установите зависимости
```bash
pip install -r requirements.txt
```

### 4. Установите системные зависимости (для Linux)
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libice6
```

## Запуск

```bash
python stereo_calibration.py
```

## Результаты

После выполнения скрипта будут созданы: 
- **depth_map.png** - Визуализация карты глубины
- **disparity_map.png** - Карта диспариты
- **color_pointcloud.ply** - 3D облако точек в цвете

Вывод в консоль: 
- Матрицы камер (K)
- Коэффициенты дисторсии (dist)
- Матрицы вращения (R) и перемещения (T)
- Эссенциальная (E) и фундаментальная (F) матрицы
- Матрица репроекции (Q)
- Статистика глубины
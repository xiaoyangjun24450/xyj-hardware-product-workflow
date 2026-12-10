# 按接口说明 v1 建电池外形
from build123d import Box, export_step, export_gltf
battery = Box(30, 20, 4)
export_step(battery, "电池.step")
export_gltf(battery, "电池.glb", binary=True)

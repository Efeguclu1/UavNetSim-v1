import math
import random
from utils import config


def get_random_start_point_3d(sim_seed):
    start_positions = []
    for i in range(config.NUMBER_OF_DRONES):
        random.seed(sim_seed + i)
        position_x = random.uniform(1, config.MAP_LENGTH - 1)
        position_y = random.uniform(1, config.MAP_WIDTH - 1)
        position_z = random.uniform(1, config.MAP_HEIGHT - 1)

        start_positions.append(tuple([position_x, position_y, position_z]))

    return start_positions

def get_customized_start_point_3d():
    start_positions = []
    for i in range(config.NUMBER_OF_DRONES):
        input_str = input('Please input the coordinates of drone, e.g., 10, 20, 1')
        position_x, position_y, position_z = map(float, input_str.split(','))

        start_positions.append(tuple([position_x, position_y, position_z]))

    return start_positions

def get_regular_start_point_3d(sim_seed):
    start_positions = []
    
    distance = 50      
    altitude =200      

    cols = math.ceil(math.sqrt(config.NUMBER_OF_DRONES))
    rows = math.ceil(config.NUMBER_OF_DRONES / cols)

    for i in range(config.NUMBER_OF_DRONES):
        row = i // cols
        col = i % cols
        x = col * distance
        y = row * distance
        start_positions.append((x, y, altitude))  # uses variable altitude

    return start_positions
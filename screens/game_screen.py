from settings import GRID_SIZE, CELL_SIZE, GRID_SPACING, COLOR_CELL, COLOR_DEAD_SHIP, COLOR_SHOT,  COLOR_SHIP, COLOR_BACKROUND, COLOR_PLAN_SHIP, CENTER_X_SPACING, CENTER_Y_SPACING, SCREEN_HEIGHT, SCREEN_WIDTH, DEBUG_MODE, ShipPlacementMode
from enum import Enum, auto
import pygame
import random

class GameStage(Enum):
    PLANNING = auto()
    READY = auto()
    PLAYING = auto()

class Turn(Enum):
    PLAYER = auto()
    ENEMY = auto()

class game_Screen:
    def __init__(self, screen, settings):
        self.screen = screen
        self.settings = settings

        self.stage = GameStage.PLANNING

        self.start_button = None
        self.main_menu_button = None

        self.turn = Turn.PLAYER
        
        self.start()

    def start(self):
        self.selected_cells = set()
        self.ship_cells = set()

        self.planning_cells = set()

        self.enemy_selected_cells = set()
        self.enemy_ship_cells = set()
        self.enemy_turn_end_time = None
        self.win_end_time = None

        self.player_win = None

        self.auto_planning(self.enemy_ship_cells)

        if self.settings.ship_placement_mode == ShipPlacementMode.AUTO:
            self.auto_planning(self.ship_cells)
            self.stage = GameStage.PLAYING

    def death_enemy_turn(self):
        self.turn = Turn.ENEMY

        while True:
            x, y = random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1)

            if (y, x) not in self.selected_cells:
                self.selected_cells.add((y, x))
                break


        self.enemy_turn_end_time = pygame.time.get_ticks() + 1

    def dummy_enemy_turn(self):
        self.turn = Turn.ENEMY
        self.enemy_turn_end_time = pygame.time.get_ticks() + random.randint(2000, 4000)

    def update_enemy_turn(self):
        if (
            self.turn == Turn.ENEMY
            and self.enemy_turn_end_time
            and pygame.time.get_ticks() >= self.enemy_turn_end_time
        ):
            self.turn = Turn.PLAYER
            self.enemy_turn_end_time = None

    def auto_planning(self, ship_list):
        while True:
            if len(ship_list) == self.settings.first_tier_ship_count:
                break

            rand1 = random.randint(0, GRID_SIZE - 1)
            rand2 = random.randint(0, GRID_SIZE - 1)

            if (rand1, rand2) in ship_list:
                continue

            ship_list.add((rand1, rand2))

    def manual_planning(self, horizontal_offset, horizontal_cell, vertical_offset, vertical_cell, step, event):
        if (
            0 <= horizontal_cell < GRID_SIZE
            and 0 <= vertical_cell < GRID_SIZE
            and horizontal_offset % step < CELL_SIZE
            and vertical_offset % step < CELL_SIZE
        ):
            if event.button == 1:
                if len(self.ship_cells) < self.settings.first_tier_ship_count:
                    self.ship_cells.add((horizontal_cell, vertical_cell))
            elif event.button == 3:
                if not (horizontal_cell, vertical_cell) in self.ship_cells:
                    return

                self.ship_cells.remove((horizontal_cell, vertical_cell))

        if len(self.ship_cells) == self.settings.first_tier_ship_count:
            self.stage = GameStage.READY
        else:
            self.stage = GameStage.PLANNING

    def handle_events(self, events):
        if self.player_win != None and self.win_end_time != None and pygame.time.get_ticks() >= self.win_end_time:
            return "main_menu"

        self.update_enemy_turn()
        step = CELL_SIZE + GRID_SPACING

        for event in events:
            if event.type != pygame.MOUSEBUTTONDOWN or not event.button == 1 and not event.button == 3:
                continue

            if self.stage == GameStage.PLAYING and self.turn == Turn.ENEMY:
                continue

            x, y = event.pos
            horizontal_offset = x - CENTER_Y_SPACING + (SCREEN_WIDTH * 0.25)
            vertical_offset = y - CENTER_X_SPACING
            horizontal_cell = horizontal_offset // step
            vertical_cell = vertical_offset // step

            if self.start_button != None and self.stage == GameStage.READY:
                if self.start_button.collidepoint((x, y)):
                    self.stage = GameStage.PLAYING

            if self.main_menu_button != None:
                if self.main_menu_button.collidepoint((x, y)):
                    return "main_menu"
                    

            if not self.stage == GameStage.PLAYING:
                if self.settings.ship_placement_mode == ShipPlacementMode.AUTO:
                    self.auto_planning(self.ship_cells)
                    self.stage = GameStage.PLAYING
                    
                elif self.settings.ship_placement_mode == ShipPlacementMode.MANUAL:
                    self.manual_planning(horizontal_offset, horizontal_cell, vertical_offset, vertical_cell, step, event)
                    return

            if self.stage == GameStage.PLAYING:
                if event.button != 1:
                    continue

                enemy_horizontal_offset = x - CENTER_Y_SPACING - (SCREEN_WIDTH * 0.25)

                if (
                    0 <= enemy_horizontal_offset // step < GRID_SIZE
                    and 0 <= vertical_cell < GRID_SIZE
                    and enemy_horizontal_offset % step < CELL_SIZE
                    and vertical_offset % step < CELL_SIZE
                ):
                    enemy_cell = (int(enemy_horizontal_offset // step), int(vertical_cell))
                    if enemy_cell not in self.enemy_selected_cells:
                        self.enemy_selected_cells.add(enemy_cell)
                        self.death_enemy_turn()


            killed_ships = 0
            enemy_killed_ships = 0
            for y in range(GRID_SIZE):
                for x in range(GRID_SIZE):
                    if (y, x) in self.selected_cells and (y, x) in self.ship_cells:
                        killed_ships += 1
                    if (y, x) in self.enemy_selected_cells and (y, x) in self.enemy_ship_cells:
                        enemy_killed_ships += 1

            if killed_ships == self.settings.first_tier_ship_count and self.win_end_time == None:
                self.player_win = False
                self.win_end_time = pygame.time.get_ticks() + 1000
            elif enemy_killed_ships == self.settings.first_tier_ship_count and self.win_end_time == None:
                self.player_win = True
                self.win_end_time = pygame.time.get_ticks() + 1000
                    
    def draw(self, font):
        text = font.render("Your board", False, (0,0,0))
        self.screen.blit(text, ((((CELL_SIZE + GRID_SPACING) * ((GRID_SIZE - 1) // 2)) + CENTER_Y_SPACING - (SCREEN_WIDTH * 0.25)) - text.get_size()[1], SCREEN_WIDTH * 0.02))

        placement_text = font.render("Enemy's board", False, (0,0,0))
        self.screen.blit(placement_text, ((((CELL_SIZE + GRID_SPACING) * ((GRID_SIZE - 1) // 2)) + CENTER_Y_SPACING + (SCREEN_WIDTH * 0.25)) - placement_text.get_size()[1], SCREEN_WIDTH * 0.02))

        if self.stage == GameStage.PLAYING:
            if self.player_win != None:
                if self.player_win == True:
                    turn_text = font.render("You have won", False, (0,0,0))
                else:
                    turn_text = font.render("The enemy has won", False, (0,0,0))

                

            elif self.turn == Turn.PLAYER:
                turn_text = font.render("Your Turn", False, (0,0,0))
            elif self.turn == Turn.ENEMY:
                turn_text = font.render("Enemy's Turn", False, (0,0,0))
        else:
            turn_text = font.render(f"Place your ships ({len(self.ship_cells)}/{self.settings.first_tier_ship_count})", False, (0,0,0))

        self.screen.blit(turn_text, ((SCREEN_WIDTH // 2) - (turn_text.get_size()[0] // 2), (SCREEN_HEIGHT * 0.05)))


        main_menu_text = font.render("Main Menu", False, (0,0,0))

        self.main_menu_button = pygame.draw.rect(
            self.screen,
            COLOR_BACKROUND,
            pygame.Rect(
                SCREEN_WIDTH * 0.005,
                SCREEN_HEIGHT * 0.95,
                main_menu_text.get_size()[0],
                main_menu_text.get_size()[1]
            )
        )

        self.screen.blit(main_menu_text, (SCREEN_WIDTH * 0.005, SCREEN_HEIGHT * 0.95))

        if self.stage != GameStage.PLAYING:
            start_text_size = font.render("Start Game", False, COLOR_BACKROUND).get_size()

            self.start_button = pygame.draw.rect(
                self.screen,
                COLOR_BACKROUND,
                pygame.Rect(
                    (SCREEN_WIDTH // 2) - (start_text_size[0] // 2),
                    SCREEN_HEIGHT - (SCREEN_HEIGHT * 0.10),
                    start_text_size[0],
                    start_text_size[1]
                )
            )

            if self.stage == GameStage.PLANNING:
                ready_text = font.render("Start Game", False, (150,150,150))
                self.screen.blit(ready_text, ((SCREEN_WIDTH // 2) - (ready_text.get_size()[0] // 2), SCREEN_HEIGHT - (SCREEN_HEIGHT * 0.10)))
            elif self.stage == GameStage.READY:
                ready_text = font.render("Start Game", False, (0,0,0))
                self.screen.blit(ready_text, ((SCREEN_WIDTH // 2) - (ready_text.get_size()[0] // 2), SCREEN_HEIGHT - (SCREEN_HEIGHT * 0.10)))
        
        # make invisible rect to act as button or make a decorative rect with border radius and backround color

        mouse_pos = pygame.mouse.get_pos()

        step = CELL_SIZE + GRID_SPACING
        horizontal_offset = mouse_pos[0] - CENTER_Y_SPACING + (SCREEN_WIDTH * 0.25)
        vertical_offset = mouse_pos[1] - CENTER_X_SPACING
        horizontal_cell = horizontal_offset // step
        vertical_cell = vertical_offset // step
        self.planning_cells.clear()

        if (
            0 <= horizontal_cell < GRID_SIZE
            and 0 <= vertical_cell < GRID_SIZE
            and horizontal_offset % step < CELL_SIZE
            and vertical_offset % step < CELL_SIZE
        ):
            self.planning_cells.add((horizontal_cell, vertical_cell))

        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                color = COLOR_CELL
                if (y, x) in self.selected_cells and (y, x) in self.ship_cells:
                    color = COLOR_DEAD_SHIP
                elif (y, x) in self.ship_cells:
                    color = COLOR_SHIP
                elif (y, x) in self.selected_cells:
                    color = COLOR_SHOT
                elif (y, x) in self.planning_cells:
                    color = COLOR_PLAN_SHIP
    
                pygame.draw.rect(
                    self.screen,
                    color,
                    pygame.Rect(
                        ((CELL_SIZE + GRID_SPACING) * y) + CENTER_Y_SPACING - (SCREEN_WIDTH * 0.25),
                        ((CELL_SIZE + GRID_SPACING) * x) + CENTER_X_SPACING,
                        CELL_SIZE,
                        CELL_SIZE))

                color = COLOR_CELL
                if (y, x) in self.enemy_selected_cells and (y, x) in self.enemy_ship_cells:
                    color = COLOR_DEAD_SHIP
                elif (y, x) in self.enemy_ship_cells and DEBUG_MODE:
                    color = COLOR_SHIP
                elif (y, x) in self.enemy_selected_cells:
                    color = COLOR_SHOT

                pygame.draw.rect(
                    self.screen,
                    color,
                    pygame.Rect(
                        ((CELL_SIZE + GRID_SPACING) * y) + CENTER_Y_SPACING + (SCREEN_WIDTH * 0.25),
                        ((CELL_SIZE + GRID_SPACING) * x) + CENTER_X_SPACING,
                        CELL_SIZE,
                        CELL_SIZE))
import pygame
import random
import operator

# Initialize Pygame
pygame.init()

# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("MATH XP")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)

# Game Fonts
FONT = pygame.font.Font(None, 50)
SMALL_FONT = pygame.font.Font(None, 36)

# Game variables
GRAVITY = 0.5
JUMP_STRENGTH = -15
PLAYER_SPEED = 5 # Player's horizontal speed

# Game States
STATE_COLLECTING = "collecting"
STATE_ANSWERING = "answering"
STATE_GAME_OVER = "game_over" # General game over state (can be used for initial screen)
STATE_GAME_OVER_MISSED_BLOCK = "game_over_missed_block"
STATE_GAME_OVER_WRONG_ANSWER = "game_over_wrong_answer"

LEVEL_WIDTH = 3000 # Width of the entire game world

SCALE_FACTOR = 4 # Global scaling for player character sprites

def slice_spritesheet(sheet, start, size, columns, scale_factor):
    """
    Slices a spritesheet into a list of frames.
    :param sheet: The spritesheet image.
    :param start: A tuple (x, y) of the top-left corner of the first frame.
    :param size: A tuple (width, height) of each frame.
    :param columns: The number of frames (columns) in the row.
    :param scale_factor: The factor to scale each frame by.
    """
    frames = []
    for i in range(columns):
        location = (start[0] + (size[0] * i), start[1])
        frame = sheet.subsurface(pygame.Rect(location, size))
        scaled_frame = pygame.transform.scale(frame, (size[0] * scale_factor, size[1] * scale_factor))
        frames.append(scaled_frame)
    return frames

class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.load_animations()
        
        self.current_frame = 0
        self.last_update = pygame.time.get_ticks()
        self.animation_speed = 100 # Milliseconds per frame

        self.image = self.animations["idle"][0]
        # Adjust rect for scaled image
        self.rect = self.image.get_rect(center=(100, SCREEN_HEIGHT - 50))
        
        self.velocity_x = 0
        self.velocity_y = 0
        self.on_ground = True
        self.direction = "right"

    def load_animations(self):
        self.animations = {}
        spritesheet = pygame.image.load("assets/zombie sprite sheet/zombie_spritesheet.png").convert_alpha()
        
        # From the PDF, frames are 32x32
        # Row 1: Idle (using 2 frames as per user feedback)
        self.animations["idle"] = slice_spritesheet(spritesheet, (0, 0), (32, 32), 2, SCALE_FACTOR)
        # Row 2: Walk (assuming 8 frames)
        self.animations["walk"] = slice_spritesheet(spritesheet, (0, 32), (32, 32), 8, SCALE_FACTOR)

    def go_left(self):
        self.velocity_x = -PLAYER_SPEED
        self.direction = "left"

    def go_right(self):
        self.velocity_x = PLAYER_SPEED
        self.direction = "right"

    def stop(self):
        self.velocity_x = 0

    def jump(self):
        if self.on_ground:
            self.velocity_y = JUMP_STRENGTH
            self.on_ground = False

    def animate(self):
        now = pygame.time.get_ticks()
        
        # Determine animation state
        state = "idle"
        if self.velocity_x != 0 and self.on_ground:
            state = "walk"
        
        # Check if enough time has passed for the next frame
        if now - self.last_update > self.animation_speed:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.animations[state])
            
            # Get the new frame and handle flipping
            new_image = self.animations[state][self.current_frame]
            if self.direction == "left":
                self.image = pygame.transform.flip(new_image, True, False)
            else:
                self.image = new_image

    def update(self):
        self.animate()

        # Horizontal movement (clamped to level width)
        self.rect.x += self.velocity_x
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > LEVEL_WIDTH:
            self.rect.right = LEVEL_WIDTH

        # Vertical movement
        self.velocity_y += GRAVITY
        self.rect.y += self.velocity_y
        if self.rect.bottom >= SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT
            self.velocity_y = 0
            self.on_ground = True

class ItemBox(pygame.sprite.Sprite):
    def __init__(self, value, position):
        super().__init__()
        self.value = str(value)
        self.image = pygame.Surface([50, 50])
        self.image.fill(BLUE)
        self.rect = self.image.get_rect(center=position)
        text = FONT.render(self.value, True, WHITE)
        text_rect = text.get_rect(center=self.image.get_rect().center)
        self.image.blit(text, text_rect)

class AnswerPlatform(pygame.sprite.Sprite):
    def __init__(self, value, position, is_correct):
        super().__init__()
        self.value = value
        self.is_correct = is_correct
        self.image = pygame.Surface([150, 40])
        self.image.fill(BLACK)
        self.rect = self.image.get_rect(center=position)
        text = FONT.render(str(self.value), True, WHITE)
        text_rect = text.get_rect(center=self.image.get_rect().center)
        self.image.blit(text, text_rect)

def generate_problem():
    operators = {'+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv}
    op_symbols = ['+', '-', '*', '/']
    
    op_symbol = random.choice(op_symbols)
    
    if op_symbol == '/':
        # Ensure whole number division
        num2 = random.randint(1, 9)
        result = random.randint(1, 9)
        num1 = num2 * result
    elif op_symbol == '-':
        # Ensure positive result for subtraction
        num1 = random.randint(1, 9)
        num2 = random.randint(1, num1) # num2 must be less than or equal to num1
    else:
        num1 = random.randint(1, 9)
        num2 = random.randint(1, 9)
    
    problem = (num1, op_symbol, num2)
    answer = int(operators[op_symbol](num1, num2)) # Ensure integer answer for division
    return problem, answer

def show_game_over_screen(clock, final_score, message_type, correct_ans=None):
    """Shows the game over screen with a try again button."""
    screen.fill(WHITE)
    
    # Draw Game Over Text based on message_type
    if message_type == "wrong_answer":
        wrong_text = FONT.render("WRONG", True, RED)
        wrong_text_rect = wrong_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 120))
        screen.blit(wrong_text, wrong_text_rect)

        correct_ans_text = FONT.render(f"The correct answer is {correct_ans}", True, GREEN)
        correct_ans_text_rect = correct_ans_text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 70))
        screen.blit(correct_ans_text, correct_ans_text_rect)

        message_line2 = f"Final Score: {final_score}"
        text = SMALL_FONT.render(message_line2, True, BLACK)
        text_rect = text.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 20))
        screen.blit(text, text_rect)
    elif message_type == "missed_block":
        message_line1 = "GAME OVER! oh uh, You Missed a block :("
        text_line1 = FONT.render(message_line1, True, BLACK)
        text_line1_rect = text_line1.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 80))
        screen.blit(text_line1, text_line1_rect)

        message_line2 = f"Final Score: {final_score}"
        text_line2 = SMALL_FONT.render(message_line2, True, BLACK)
        text_line2_rect = text_line2.get_rect(center=(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 20))
        screen.blit(text_line2, text_line2_rect)

    # Draw Button
    button_rect = pygame.Rect(0, 0, 200, 50)
    button_rect.center = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 50) # Shift button down a bit
    pygame.draw.rect(screen, GREEN, button_rect)
    button_text = SMALL_FONT.render("Try Again", True, BLACK)
    button_text_rect = button_text.get_rect(center=button_rect.center)
    screen.blit(button_text, button_text_rect)
    
    pygame.display.flip()

    # Wait for player input
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if button_rect.collidepoint(event.pos):
                    return "restart"
        clock.tick(60)

def main():
    game_state = STATE_COLLECTING
    clock = pygame.time.Clock()
    
    player = Player()
    player_group = pygame.sprite.Group(player)

    problem, correct_answer = generate_problem()
    problem_parts_collected = []
    
    item_boxes = pygame.sprite.Group()
    answer_platforms = pygame.sprite.Group()
    
    score = 0
    
    def setup_collecting_phase():
        nonlocal problem, correct_answer, problem_parts_collected, item_boxes
        problem, correct_answer = generate_problem()
        problem_parts_collected = []
        item_boxes.empty()
        answer_platforms.empty()
        
        # Create item boxes spaced far apart in the level
        for i, part in enumerate(problem):
            item_boxes.add(ItemBox(part, (600 + i * 400, 250)))
        return STATE_COLLECTING

    game_state = setup_collecting_phase()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            # Player movement
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    player.go_left()
                if event.key == pygame.K_RIGHT:
                    player.go_right()
                if event.key == pygame.K_SPACE:
                    player.jump()
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_LEFT and player.velocity_x < 0:
                    player.stop()
                if event.key == pygame.K_RIGHT and player.velocity_x > 0:
                    player.stop()

        screen.fill(WHITE)
        
        # --- Game Over Screen Call ---
        # The game_state will be one of the specific game over states
        # before this general game_over check
        if game_state in [STATE_GAME_OVER_WRONG_ANSWER, STATE_GAME_OVER_MISSED_BLOCK]:
            message_type = "wrong_answer" if game_state == STATE_GAME_OVER_WRONG_ANSWER else "missed_block"
            action = show_game_over_screen(clock, score, message_type, correct_answer)

            if action == "quit":
                running = False
            elif action == "restart":
                # Reset game for another round
                player = Player()
                player_group = pygame.sprite.Group(player)
                score = 0
                game_state = setup_collecting_phase()
            continue # Skip rest of the main loop this frame

        # Update
        player_group.update()
        
        # Logic
        if game_state == STATE_COLLECTING:
            hud_text = FONT.render(" ".join(problem_parts_collected), True, BLACK)
            screen.blit(hud_text, (20, 20))

            collided_boxes = pygame.sprite.spritecollide(player, item_boxes, True)
            if collided_boxes:
                for box in collided_boxes:
                    # Maintain order of collection
                    if box.value == str(problem[len(problem_parts_collected)]):
                        problem_parts_collected.append(box.value)
                    else:
                        # Collected out of order
                        # This triggers a 'missed block' type game over
                        game_state = STATE_GAME_OVER_MISSED_BLOCK

            if len(problem_parts_collected) == len(problem):
                game_state = STATE_ANSWERING
                # Create answer platforms spaced far apart
                answers = {correct_answer}
                while len(answers) < 3:
                    wrong_answer = correct_answer + random.randint(-5, 5)
                    if wrong_answer != correct_answer and wrong_answer not in answers:
                        answers.add(wrong_answer)
                
                answer_list = list(answers)
                random.shuffle(answer_list)

                # Get the player's current position to spawn platforms ahead of them
                last_box_pos_x = player.rect.centerx
                
                positions = [(last_box_pos_x + 300, 400), (last_box_pos_x + 500, 400), (last_box_pos_x + 700, 400)]
                random.shuffle(positions) # Randomize platform positions

                for i, ans in enumerate(answer_list):
                    is_correct = (ans == correct_answer)
                    answer_platforms.add(AnswerPlatform(ans, positions[i], is_correct))

        elif game_state == STATE_ANSWERING:
            problem_text = FONT.render(" ".join(problem_parts_collected) + " = ?", True, BLACK)
            screen.blit(problem_text, (20, 20))

            collided_platforms = pygame.sprite.spritecollide(player, answer_platforms, False)
            if collided_platforms:
                platform = collided_platforms[0]
                if platform.is_correct:
                    score += 1
                    game_state = setup_collecting_phase() # Next problem
                else:
                    game_state = STATE_GAME_OVER_WRONG_ANSWER
            
            # If platforms go off screen without selection, it's game over
            if not answer_platforms: # All platforms are gone
                game_state = STATE_GAME_OVER_MISSED_BLOCK
        
        # Camera logic
        camera_x = 0
        if player.rect.centerx > SCREEN_WIDTH / 2:
            camera_x = player.rect.centerx - SCREEN_WIDTH / 2
        
        # Clamp camera scroll to level boundaries
        camera_x = max(0, camera_x)
        camera_x = min(camera_x, LEVEL_WIDTH - SCREEN_WIDTH)

        # Draw all sprites with camera offset
        for sprite in player_group:
            screen.blit(sprite.image, sprite.rect.move(-camera_x, 0))
        for sprite in item_boxes:
            screen.blit(sprite.image, sprite.rect.move(-camera_x, 0))
        for sprite in answer_platforms:
            screen.blit(sprite.image, sprite.rect.move(-camera_x, 0))
        
        # Display score (fixed position, not affected by camera)
        score_text = SMALL_FONT.render(f"Score: {score}", True, BLACK)
        screen.blit(score_text, (SCREEN_WIDTH - 150, 20))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
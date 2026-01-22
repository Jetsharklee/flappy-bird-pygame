#! /usr/bin/env python3

"""Flappy Bird, implemented using Pygame."""

import math
import os
from random import randint
from collections import deque

import pygame
from pygame.locals import *


FPS = 60
ANIMATION_SPEED = 0.18  # pixels per millisecond
WIN_WIDTH = 284 * 2     # BG image size: 284x512 px; tiled twice
WIN_HEIGHT = 512


class Bird(pygame.sprite.Sprite):
    """Represents the bird controlled by the player.

    The bird is the 'hero' of this game.  The player can make it climb
    (ascend quickly), otherwise it sinks (descends more slowly).  It must
    pass through the space in between pipes (for every pipe passed, one
    point is scored); if it crashes into a pipe, the game ends.

    Attributes:
    x: The bird's X coordinate.
    y: The bird's Y coordinate.
    msec_to_climb: The number of milliseconds left to climb, where a
        complete climb lasts Bird.CLIMB_DURATION milliseconds.
    speed_modifier: Current speed modifier due to circle effects.
    gravity_modifier: Current gravity modifier due to circle effects.
    effect_end_time: Time when current effects expire.

    Constants:
    WIDTH: The width, in pixels, of the bird's image.
    HEIGHT: The height, in pixels, of the bird's image.
    SINK_SPEED: With which speed, in pixels per millisecond, the bird
        descends in one second while not climbing.
    CLIMB_SPEED: With which speed, in pixels per millisecond, the bird
        ascends in one second while climbing, on average.  See also the
        Bird.update docstring.
    CLIMB_DURATION: The number of milliseconds it takes the bird to
        execute a complete climb.
    """

    WIDTH = HEIGHT = 32
    SINK_SPEED = 0.12  # Reduced from 0.18 for slower fall
    CLIMB_SPEED = 0.3
    CLIMB_DURATION = 333.3

    def __init__(self, x, y, msec_to_climb, images):
        """Initialise a new Bird instance.

        Arguments:
        x: The bird's initial X coordinate.
        y: The bird's initial Y coordinate.
        msec_to_climb: The number of milliseconds left to climb, where a
            complete climb lasts Bird.CLIMB_DURATION milliseconds.  Use
            this if you want the bird to make a (small?) climb at the
            very beginning of the game.
        images: A tuple containing the images used by this bird.  It
            must contain the following images, in the following order:
                0. image of the bird with its wing pointing upward
                1. image of the bird with its wing pointing downward
        """
        super(Bird, self).__init__()
        self.x, self.y = x, y
        self.msec_to_climb = msec_to_climb
        self._img_wingup, self._img_wingdown = images
        self._mask_wingup = pygame.mask.from_surface(self._img_wingup)
        self._mask_wingdown = pygame.mask.from_surface(self._img_wingdown)
        self.speed_modifier = 1.0  # Normal speed
        self.gravity_modifier = 1.0  # Normal gravity
        self.effect_end_time = 0  # No active effects

    def update(self, delta_frames=1):
        """Update the bird's position.

        This function uses the cosine function to achieve a smooth climb:
        In the first and last few frames, the bird climbs very little, in the
        middle of the climb, it climbs a lot.
        One complete climb lasts CLIMB_DURATION milliseconds, during which
        the bird ascends with an average speed of CLIMB_SPEED px/ms.
        This Bird's msec_to_climb attribute will automatically be
        decreased accordingly if it was > 0 when this method was called.

        Arguments:
        delta_frames: The number of frames elapsed since this method was
            last called.
        """
        # Check if effects have expired
        current_time = pygame.time.get_ticks()
        if current_time > self.effect_end_time:
            self.speed_modifier = 1.0
            self.gravity_modifier = 1.0
        
        if self.msec_to_climb > 0:
            frac_climb_done = 1 - self.msec_to_climb/Bird.CLIMB_DURATION
            climb_speed = Bird.CLIMB_SPEED * self.speed_modifier
            self.y -= (climb_speed * frames_to_msec(delta_frames) *
                       (1 - math.cos(frac_climb_done * math.pi)))
            self.msec_to_climb -= frames_to_msec(delta_frames)
        else:
            sink_speed = Bird.SINK_SPEED * self.gravity_modifier
            self.y += sink_speed * frames_to_msec(delta_frames)

    @property
    def image(self):
        """Get a Surface containing this bird's image.

        This will decide whether to return an image where the bird's
        visible wing is pointing upward or where it is pointing downward
        based on pygame.time.get_ticks().  This will animate the flapping
        bird, even though pygame doesn't support animated GIFs.
        """
        if pygame.time.get_ticks() % 500 >= 250:
            return self._img_wingup
        else:
            return self._img_wingdown

    @property
    def mask(self):
        """Get a bitmask for use in collision detection.

        The bitmask excludes all pixels in self.image with a
        transparency greater than 127."""
        if pygame.time.get_ticks() % 500 >= 250:
            return self._mask_wingup
        else:
            return self._mask_wingdown

    @property
    def rect(self):
        """Get the bird's position, width, and height, as a pygame.Rect."""
        return Rect(self.x, self.y, Bird.WIDTH, Bird.HEIGHT)


class Circle(pygame.sprite.Sprite):
    """Represents a dynamic circular obstacle.

    Circles float up and down the screen and have different effects
    when collided with the bird based on their color.

    Attributes:
    x: The Circle's X position.
    y: The Circle's Y position.
    color: The color of the circle ('red', 'orange', or 'yellow').
    speed: The vertical speed of the circle in pixels per millisecond.
    direction: The direction of movement (1 for down, -1 for up).
    start_time: The time when the circle was created for animation purposes.
    
    Constants:
    WIDTH: The width of the circle, same as pipe width.
    RED_SPEED: Speed for red circle (2 seconds to traverse screen height).
    ORANGE_SPEED: Speed for orange circle (1.5 seconds to traverse screen height).
    YELLOW_SPEED: Speed for yellow circle (1.75 seconds to traverse screen height).
    RED_SIZE: Size of red circle (1/6 of screen height).
    ORANGE_SIZE: Size of orange circle (1/6 of screen height).
    YELLOW_SIZE: Size of yellow circle (1/4 of screen height).
    """
    
    WIDTH = 80  # Same as pipe width
    RED_SPEED = WIN_HEIGHT / 2000.0  # 2 seconds to traverse screen
    ORANGE_SPEED = WIN_HEIGHT / 1500.0  # 1.5 seconds to traverse screen
    YELLOW_SPEED = WIN_HEIGHT / 1750.0  # 1.75 seconds to traverse screen
    RED_SIZE = WIN_HEIGHT // 6
    ORANGE_SIZE = WIN_HEIGHT // 6
    YELLOW_SIZE = WIN_HEIGHT // 4
    
    def __init__(self, x, color):
        """Initialize a new Circle instance.
        
        Arguments:
        x: The circle's initial X position.
        color: The color of the circle ('red', 'orange', or 'yellow').
        """
        super(Circle, self).__init__()
        self.x = x
        self.color = color
        self.start_time = pygame.time.get_ticks()
        self.direction = 1  # Start moving down
        
        # Set properties based on color
        if color == 'red':
            self.speed = self.RED_SPEED
            self.size = self.RED_SIZE
            self.base_y = WIN_HEIGHT // 2 - self.size // 2
        elif color == 'orange':
            self.speed = self.ORANGE_SPEED
            self.size = self.ORANGE_SIZE
            self.base_y = WIN_HEIGHT // 3 - self.size // 2
        else:  # yellow
            self.speed = self.YELLOW_SPEED
            self.size = self.YELLOW_SIZE
            self.base_y = WIN_HEIGHT * 2 // 3 - self.size // 2
        
        self.y = self.base_y
        
        # Create circle image
        self.image = pygame.Surface((self.size, self.size), SRCALPHA)
        self.image.convert()
        
        # Set color
        if color == 'red':
            circle_color = (255, 0, 0)
        elif color == 'orange':
            circle_color = (255, 165, 0)
        else:  # yellow
            circle_color = (255, 255, 0)
        
        pygame.draw.circle(self.image, circle_color, (self.size//2, self.size//2), self.size//2)
        self.mask = pygame.mask.from_surface(self.image)
    
    def update(self, delta_frames=1):
        """Update the Circle's position.
        
        Arguments:
        delta_frames: The number of frames elapsed since this method was
            last called.
        """
        # Move horizontally (leftward) - faster than pipes to be more visible
        self.x -= ANIMATION_SPEED * 2 * frames_to_msec(delta_frames)  # Double speed
        
        # Move up and down in a sine wave pattern
        current_time = pygame.time.get_ticks()
        time_elapsed = current_time - self.start_time
        
        # Create floating motion using sine wave
        amplitude = self.size // 3  # Reduced amplitude for better gameplay
        frequency = 0.003  # Controls the speed of floating
        self.y = self.base_y + amplitude * math.sin(time_elapsed * frequency)
    
    @property
    def rect(self):
        """Get the Circle's position, width, and height, as a pygame.Rect."""
        return Rect(self.x, self.y, self.size, self.size)
    
    def collides_with(self, bird):
        """Get whether the bird collides with this Circle.
        
        Arguments:
        bird: The Bird which should be tested for collision with this
            Circle.
        """
        return pygame.sprite.collide_mask(self, bird)
    
    @property
    def visible(self):
        """Get whether this Circle is on screen, visible to the player."""
        return -self.size < self.x < WIN_WIDTH


class PipePair(pygame.sprite.Sprite):
    """Represents an obstacle.

    A PipePair has a top and a bottom pipe, and only between them can
    the bird pass -- if it collides with either part, the game is over.

    Attributes:
    x: The PipePair's X position.  This is a float, to make movement
        smoother.  Note that there is no y attribute, as it will only
        ever be 0.
    image: A pygame.Surface which can be blitted to the display surface
        to display the PipePair.
    mask: A bitmask which excludes all pixels in self.image with a
        transparency greater than 127.  This can be used for collision
        detection.
    top_pieces: The number of pieces, including the end piece, in the
        top pipe.
    bottom_pieces: The number of pieces, including the end piece, in
        the bottom pipe.

    Constants:
    WIDTH: The width, in pixels, of a pipe piece.  Because a pipe is
        only one piece wide, this is also the width of a PipePair's
        image.
    PIECE_HEIGHT: The height, in pixels, of a pipe piece.
    ADD_INTERVAL: The interval, in milliseconds, in between adding new
        pipes.
    """

    WIDTH = 80
    PIECE_HEIGHT = 32
    ADD_INTERVAL = 3000

    def __init__(self, pipe_end_img, pipe_body_img):
        """Initialises a new random PipePair.

        The new PipePair will automatically be assigned an x attribute of
        float(WIN_WIDTH - 1).

        Arguments:
        pipe_end_img: The image to use to represent a pipe's end piece.
        pipe_body_img: The image to use to represent one horizontal slice
            of a pipe's body.
        """
        self.x = float(WIN_WIDTH - 1)
        self.score_counted = False

        self.image = pygame.Surface((PipePair.WIDTH, WIN_HEIGHT), SRCALPHA)
        self.image.convert()   # speeds up blitting
        self.image.fill((0, 0, 0, 0))
        total_pipe_body_pieces = int(
            (WIN_HEIGHT -                  # fill window from top to bottom
             3 * Bird.HEIGHT -             # make room for bird to fit through
             3 * PipePair.PIECE_HEIGHT) /  # 2 end pieces + 1 body piece
            PipePair.PIECE_HEIGHT          # to get number of pipe pieces
        )
        self.bottom_pieces = randint(1, total_pipe_body_pieces)
        self.top_pieces = total_pipe_body_pieces - self.bottom_pieces

        # bottom pipe
        for i in range(1, self.bottom_pieces + 1):
            piece_pos = (0, WIN_HEIGHT - i*PipePair.PIECE_HEIGHT)
            self.image.blit(pipe_body_img, piece_pos)
        bottom_pipe_end_y = WIN_HEIGHT - self.bottom_height_px
        bottom_end_piece_pos = (0, bottom_pipe_end_y - PipePair.PIECE_HEIGHT)
        self.image.blit(pipe_end_img, bottom_end_piece_pos)

        # top pipe
        for i in range(self.top_pieces):
            self.image.blit(pipe_body_img, (0, i * PipePair.PIECE_HEIGHT))
        top_pipe_end_y = self.top_height_px
        self.image.blit(pipe_end_img, (0, top_pipe_end_y))

        # compensate for added end pieces
        self.top_pieces += 1
        self.bottom_pieces += 1

        # for collision detection
        self.mask = pygame.mask.from_surface(self.image)

    @property
    def top_height_px(self):
        """Get the top pipe's height, in pixels."""
        return self.top_pieces * PipePair.PIECE_HEIGHT

    @property
    def bottom_height_px(self):
        """Get the bottom pipe's height, in pixels."""
        return self.bottom_pieces * PipePair.PIECE_HEIGHT

    @property
    def visible(self):
        """Get whether this PipePair on screen, visible to the player."""
        return -PipePair.WIDTH < self.x < WIN_WIDTH

    @property
    def rect(self):
        """Get the Rect which contains this PipePair."""
        return Rect(self.x, 0, PipePair.WIDTH, PipePair.PIECE_HEIGHT)

    def update(self, delta_frames=1):
        """Update the PipePair's position.

        Arguments:
        delta_frames: The number of frames elapsed since this method was
            last called.
        """
        self.x -= ANIMATION_SPEED * frames_to_msec(delta_frames)

    def collides_with(self, bird):
        """Get whether the bird collides with a pipe in this PipePair.

        Arguments:
        bird: The Bird which should be tested for collision with this
            PipePair.
        """
        return pygame.sprite.collide_mask(self, bird)


def load_images():
    """Load all images required by the game and return a dict of them.

    The returned dict has the following keys:
    background: The game's background image.
    bird-wingup: An image of the bird with its wing pointing upward.
        Use this and bird-wingdown to create a flapping bird.
    bird-wingdown: An image of the bird with its wing pointing downward.
        Use this and bird-wingup to create a flapping bird.
    pipe-end: An image of a pipe's end piece (the slightly wider bit).
        Use this and pipe-body to make pipes.
    pipe-body: An image of a slice of a pipe's body.  Use this and
        pipe-body to make pipes.
    """

    def load_image(img_file_name):
        """Return the loaded pygame image with the specified file name.

        This function looks for images in the game's images folder
        (dirname(__file__)/images/). All images are converted before being
        returned to speed up blitting.

        Arguments:
        img_file_name: The file name (including its extension, e.g.
            '.png') of the required image, without a file path.
        """
        # Look for images relative to this script, so we don't have to "cd" to
        # the script's directory before running it.
        # See also: https://github.com/TimoWilken/flappy-bird-pygame/pull/3
        file_name = os.path.join(os.path.dirname(__file__),
                                 'images', img_file_name)
        img = pygame.image.load(file_name)
        img.convert()
        return img

    return {'background': load_image('background.png'),
            'pipe-end': load_image('pipe_end.png'),
            'pipe-body': load_image('pipe_body.png'),
            # images for animating the flapping bird -- animated GIFs are
            # not supported in pygame
            'bird-wingup': load_image('bird_wing_up.png'),
            'bird-wingdown': load_image('bird_wing_down.png')}


def get_random_circle_type():
    """Return a random circle type based on the 3:2:1 ratio (red:orange:yellow)."""
    import random
    rand = random.randint(1, 6)  # Total ratio parts: 3 + 2 + 1 = 6
    if rand <= 3:  # 3/6 = 50% chance for red
        return 'red'
    elif rand <= 5:  # 2/6 = 33.3% chance for orange
        return 'orange'
    else:  # 1/6 = 16.7% chance for yellow
        return 'yellow'


def frames_to_msec(frames, fps=FPS):
    """Convert frames to milliseconds at the specified framerate.

    Arguments:
    frames: How many frames to convert to milliseconds.
    fps: The framerate to use for conversion.  Default: FPS.
    """
    return 1000.0 * frames / fps


def msec_to_frames(milliseconds, fps=FPS):
    """Convert milliseconds to frames at the specified framerate.

    Arguments:
    milliseconds: How many milliseconds to convert to frames.
    fps: The framerate to use for conversion.  Default: FPS.
    """
    return fps * milliseconds / 1000.0


def main():
    """The application's entry point.

    If someone executes this module (instead of importing it, for
    example), this function is called.
    """

    pygame.init()

    display_surface = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
    pygame.display.set_caption('Pygame Flappy Bird')

    clock = pygame.time.Clock()
    score_font = pygame.font.SysFont(None, 32, bold=True)  # default font
    images = load_images()

    # the bird stays in the same x position, so bird.x is a constant
    # Start higher up to give more time before hitting ground
    bird = Bird(50, int(WIN_HEIGHT/5), 2,
                (images['bird-wingup'], images['bird-wingdown']))

    pipes = deque()
    circles = deque()

    frame_clock = 0  # this counter is only incremented if the game isn't paused
    score = 0
    done = paused = False
    
    # Circle generation timing
    last_circle_time = 0
    circle_interval = 1500  # Generate a circle every 1.5 seconds (reduced from 2s)
    
    while not done:
        clock.tick(FPS)

        # Handle this 'manually'.  If we used pygame.time.set_timer(),
        # pipe addition would be messed up when paused.
        if not (paused or frame_clock % msec_to_frames(PipePair.ADD_INTERVAL)):
            pp = PipePair(images['pipe-end'], images['pipe-body'])
            pipes.append(pp)

        # Generate circles - remove frame_clock condition to allow earlier generation
        current_time = pygame.time.get_ticks()
        if not paused and current_time - last_circle_time > circle_interval:
            circle_type = get_random_circle_type()
            circle = Circle(WIN_WIDTH + 100, circle_type)  # Start further right
            circles.append(circle)
            last_circle_time = current_time

        for e in pygame.event.get():
            if e.type == QUIT or (e.type == KEYUP and e.key == K_ESCAPE):
                done = True
                break
            elif e.type == KEYUP and e.key in (K_PAUSE, K_p):
                paused = not paused
            elif e.type == MOUSEBUTTONUP or (e.type == KEYUP and
                    e.key in (K_UP, K_RETURN, K_SPACE)):
                bird.msec_to_climb = Bird.CLIMB_DURATION

        if paused:
            continue  # don't draw anything

        # check for collisions
        pipe_collision = any(p.collides_with(bird) for p in pipes)
        
        # Check circle collisions
        circle_collision = False
        for circle in list(circles):  # Use list to avoid modification during iteration
            if circle.collides_with(bird):
                circle_collision = True
                if circle.color == 'red':
                    # Red circle: -20% speed for 5 seconds
                    bird.speed_modifier = 0.8
                    bird.effect_end_time = current_time + 5000
                elif circle.color == 'orange':
                    # Orange circle: increased gravity for 10 seconds
                    bird.gravity_modifier = 1.5
                    bird.effect_end_time = current_time + 10000
                else:  # yellow
                    # Yellow circle: game over
                    done = True
                circles.remove(circle)
                break
        
        boundary_collision = (0 >= bird.y or bird.y >= WIN_HEIGHT - Bird.HEIGHT)
        
        if pipe_collision or boundary_collision or circle_collision:
            done = True

        for x in (0, WIN_WIDTH / 2):
            display_surface.blit(images['background'], (x, 0))

        while pipes and not pipes[0].visible:
            pipes.popleft()
            
        while circles and not circles[0].visible:
            circles.popleft()

        for p in pipes:
            p.update()
            display_surface.blit(p.image, p.rect)
            
        for c in circles:
            c.update()
            display_surface.blit(c.image, c.rect)

        bird.update()
        display_surface.blit(bird.image, bird.rect)

        # update and display score
        for p in pipes:
            if p.x + PipePair.WIDTH < bird.x and not p.score_counted:
                score += 1
                p.score_counted = True

        score_surface = score_font.render(str(score), True, (255, 255, 255))
        score_x = WIN_WIDTH/2 - score_surface.get_width()/2
        display_surface.blit(score_surface, (score_x, PipePair.PIECE_HEIGHT))

        pygame.display.flip()
        frame_clock += 1
    print('Game over! Score: %i' % score)
    pygame.quit()


if __name__ == '__main__':
    # If this module had been imported, __name__ would be 'flappybird'.
    # It was executed (e.g. by double-clicking the file), so call main.
    main()

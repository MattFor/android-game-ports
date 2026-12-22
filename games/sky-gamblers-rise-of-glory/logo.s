.syntax unified
.thumb
.text
.global _start
.thumb_func
_start:                         @ r0 sprite, r1 frame, r2 x, r3 y: only the title page has frame 1, the logo
  cmp r1, #1
  bne.w paint
  push {r0-r4, lr}
  sub sp, #8
  mov r2, sp
  add r3, sp, #4
  bl size
  ldr r4, lit
base:
  add r4, pc                    @ Game::SCREEN_HEIGHT, then SCREEN_WIDTH
  ldr r2, [sp]
  ldr r3, [r4, #4]
  subs r2, r3, r2
  asrs r2, r2, #1
  subs r2, #26                  @ never past the middle: the empty part at the left of the picture is 26 wide
  bic.w r2, r2, r2, asr #31
  movs r1, #43
  muls r3, r1, r3
  asrs r3, r3, #10              @ 1/24 of the width
  cmp r2, r3
  it gt
  movgt r2, r3
  add sp, #8
  ldr r1, [sp, #8]
  add r2, r1
  str r2, [sp, #8]
  pop {r0-r4, lr}
  b.w paint
  .balign 4
lit: .word 0x2572a8 - 0x11f480 - (base - _start) - 4

.syntax unified
.thumb
.text
.global _start
.thumb_func
_start:                         @ r0 the options page: puts the Ko-fi button (assets.py) at its upper right
  push {r4-r6, lr}
  sub sp, #8
  mov r4, r0
  movw r0, #0x33c
  blx new
  mov r5, r0
  movs r6, #0
  strd r6, r6, [sp]
  movs r1, #5                   @ sprite 5, frame 2, no text
  movs r2, #2
  movs r3, #4
  bl button
  ldr r3, lit
open:
  add r3, pc                    @ HelpMenuFrame::OpenTrusteLink, which patch.py leads to port.Start.support()
  str.w r3, [r5, #0x2fc]
  str.w r6, [r5, #0x300]
  str.w r4, [r5, #0x2f0]
  ldr r3, lit + 4
base:
  add r3, pc                    @ Game::SCREEN_HEIGHT, then SCREEN_WIDTH
  ldrd r1, r2, [r3]
  lsrs r1, r1, #4
  str r1, [r5, #0x68]           @ y: 1/16 of the height
  ldr r3, [r5, #0x6c]
  subs r3, r2, r3
  sub.w r2, r2, #1920           @ to the right edge: an eighth of what is over 1920, clear of the column of buttons
  bic.w r2, r2, r2, asr #31
  sub.w r3, r3, r2, asr #3
  str r3, [r5, #0x64]
  mov r0, r4
  mov r1, r5
  add sp, #8
  pop.w {r4-r6, lr}
  b.w add
  .balign 4
lit:
  .word 0x0e42fd - 0x11ff10 - (open - _start) - 4
  .word 0x2572a8 - 0x11ff10 - (base - _start) - 4

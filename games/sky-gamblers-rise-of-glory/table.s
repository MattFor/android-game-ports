.syntax unified
.thumb
.text
.global _start
.thumb_func
_start:                         @ a row of a score table: number, rank and name, each in its own column
  push {r4-r11, lr}             @ r0 font, r1 frame with the places, r2 place of the next column, r3 of the numbers, r4 row, r5 sprite
  vpush {d8, d9}
  sub sp, #76                   @ 0 alignment of the text, 4 its width, 8 its height, 12 the text
  mov r6, r0
  mov r7, r1
  mov r8, r2
  ldr r0, [r6, #0x1c]
  ldrsh.w r0, [r0, #6]
  vmov s0, r0
  vldr s1, [r6, #0x38]
  vcvt.f32.s32 s0, s0
  vmul.f32 s0, s0, s1
  vcvt.s32.f32 s0, s0
  vmov s18, s0                  @ height of a line
  mov r2, r3
  bl column
  mov r9, r0                    @ right edge of the numbers
  movs r2, #0
  bl column
  mov r11, r0                   @ left edge of the names
  mov r2, r8
  bl column
  vmov r1, s18
  sub.w r8, r0, r1              @ right edge of the names
  mov r0, r5
  mov r1, r7
  movs r2, #0
  bl moduley
  ldr r1, [r4, #0x78]
  add.w r10, r1, r0

  add r0, sp, #12
  adr r1, number
  ldr.w r2, [r4, #0x90]
  blx sprintf
  movs r3, #2
  mov r2, r9
  bl draw

  ldr.w r4, [r4, #0xa0]
  adds r4, #0xb0                @ Target::GetName: rank and a space, or two spaces, then the name with its colours
  ldrb r7, [r4]
  adds r4, #2
  cmp r7, #32
  bls name
  strh.w r7, [sp, #12]
  vmov r0, s18
  sub.w r2, r11, r9
  sub.w r2, r2, r0, asr #2
  mov r0, r6
  add r1, sp, #12
  bl shrink
  bl measure
  mov r0, r6
  sub.w r1, r7, #32
  movs r2, #0
  bl moduley
  vmov s0, r0
  vldr s1, [r6, #0x38]
  vldr s2, [r6, #0x40]
  vcvt.f32.s32 s0, s0
  vmul.f32 s0, s0, s1
  vmul.f32 s0, s0, s2
  vcvt.s32.f32 s0, s0
  vmov r0, s0                   @ from the line up to the picture, negative
  ldr r1, [sp, #8]
  add.w r0, r0, r1, asr #1
  vmov r1, s18
  movs r2, #43
  muls r1, r2, r1
  add.w r0, r0, r1, asr #7      @ the middle of a digit is a third of a line above the line
  mov r7, r10
  sub.w r10, r10, r0
  add.w r2, r9, r11
  asrs r2, r2, #1
  movs r3, #1
  bl draw
  mov r10, r7
  mov.w r0, #0x3f800000
  str r0, [r6, #0x3c]
  str r0, [r6, #0x40]
name:
  add r0, sp, #12
  adr r1, string
  mov r2, r4
  blx sprintf
  add r0, sp
  movs r1, #0
  strb r1, [r0, #11]            @ without the space at its end
  add r0, sp, #12
  mov r1, r6
  sub.w r2, r8, r11
  bl trim
  movs r3, #0
  mov r2, r11
  bl draw
  add sp, #76
  vpop {d8, d9}
  pop {r4-r11, pc}

draw:                           @ the text at r2, alignment r3
  str r3, [sp]
  mov r3, r10
  mov r0, r6
  add r1, sp, #12
  b.w text
measure:
  mov r0, r6
  add r1, sp, #12
  add r2, sp, #4
  add r3, sp, #8
  b.w size
column:                         @ x of place r2
  push {r3, lr}
  mov r0, r5
  mov r1, r7
  bl modulex
  ldr r1, [r4, #0x74]
  add r0, r1
  pop {r3, pc}

  .balign 4
number: .asciz "%d."
  .balign 4
string: .asciz "%s"

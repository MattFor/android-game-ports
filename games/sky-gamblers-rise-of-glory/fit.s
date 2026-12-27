.syntax unified
.thumb
.text
.global _start
.thumb_func
_start:
shrink:                         @ font r0 gets the scale at which text r1 is at most r2 wide
  push {r2, r4, r5, lr}
  sub sp, #8
  mov r4, r0
  mov r2, sp
  add r3, sp, #4
  bl size
  ldr r0, [sp]
  ldr r1, [sp, #8]
  cmp r0, r1
  ble fits
  vmov s0, r1
  vmov s1, r0
  vcvt.f32.s32 s0, s0
  vcvt.f32.s32 s1, s1
  vdiv.f32 s0, s0, s1
  vstr s0, [r4, #0x3c]
  vstr s0, [r4, #0x40]
fits:
  add sp, #8
  pop {r2, r4, r5, pc}

  .balign 4
.global kills
.thumb_func
kills:                          @ CFont::DrawText for "frags/deaths" of a team: at most 2 3/4 lines wide
  push {r0-r4, lr}
  mov r4, r0
  ldr r2, [r0, #0x1c]
  ldrsh.w r2, [r2, #6]
  add.w r1, r2, r2, lsl #1
  sub.w r2, r1, r2, asr #2
  ldr r1, [sp, #4]
  bl shrink
  pop {r0-r3}
  sub sp, #8
  mov.w r12, #1
  str.w r12, [sp]
  bl text
  add sp, #8
  mov.w r0, #0x3f800000
  str r0, [r4, #0x3c]
  str r0, [r4, #0x40]
  pop {r4, pc}

.syntax unified
.thumb
.fpu neon
.text
.global _start
.thumb_func
_start:                         @ r0 sprite, r1 frame, r2 x = 0, r3 y = 0; [60] and [64]: factors that fill the screen
  vldr s0, [r0, #60]
  vldr s1, [r0, #64]
  ldr.w r12, lit
base:
  add r12, pc                   @ Game::SCREEN_HEIGHT, then SCREEN_WIDTH
  vldr s2, [r12]
  vldr s3, [r12, #4]
  vcvt.f32.s32 s2, s2
  vcvt.f32.s32 s3, s3
  vmov.f32 s4, #0.5
  vcmpe.f32 s0, s1
  vmrs APSR_nzcv, fpscr
  ble 1f
  vdiv.f32 s5, s0, s1
  vstr s0, [r0, #64]
  vmls.f32 s2, s2, s5
  vmul.f32 s2, s2, s4
  vcvt.s32.f32 s2, s2
  vmov r3, s2
  b.w paint
1:
  vdiv.f32 s5, s1, s0
  vstr s1, [r0, #60]
  vmls.f32 s3, s3, s5
  vmul.f32 s3, s3, s4
  vcvt.s32.f32 s3, s3
  vmov r2, s3
  b.w paint
  .balign 4
lit: .word 0x2572a8 - 0x11f400 - (base - _start) - 4

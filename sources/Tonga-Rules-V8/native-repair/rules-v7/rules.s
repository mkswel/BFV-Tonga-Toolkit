# Leaf inside Tonga's existing property reader. No new game hooks.
# Incoming: rax = connection, rsi = native result, rcx = BFV return PC.
# Outgoing: rax = selected pointer, ZF = continue Tonga's timer handler.
.text
.globl select_rule
select_rule:
    testq %rax,%rax
    jz unchanged
    cmpl $0x24572507,8(%rax)
    je time_limit
    movabsq $0x141b6a116,%r10
    cmpq %r10,%rcx
    jne unchanged
    # BFV's opcode 5 reads the float input named in r14d.
    cmpl $0xc560e11a,%r14d
    jne unchanged
    # Tonga saved the BFV evaluator's RSI in its verified prologue.
    movq 24(%rbp),%r10
    testq %r10,%r10
    jz unchanged
    movq 8(%r10),%r11
    testq %r11,%r11
    jz unchanged
    movabsq $0x143994c98,%rdx
    cmpq %rdx,(%r11)
    jne unchanged
    movq 40(%r11),%r11
    testq %r11,%r11
    jz unchanged
    movabsq $0x144eddbd0,%rdx
    cmpq %rdx,8(%r11)
    jne unchanged
    cmpl $0x10c67659,24(%r11)
    jne unchanged
    # Exactly Breakthrough/Breakthrough's initial tickets expression.
    # Keep BFV's other inputs intact. Never multiply a previous result.
    movl (%rsi),%edx
    movl %edx,raw_scale(%rip)
    lock incl matched(%rip)
    movl room_scale(%rip),%edx
    cmpl $0x3f800000,%edx
    je unchanged
    cmpl $0x00800000,%edx
    jb unchanged
    cmpl $0x7f800000,%edx
    jae unchanged
    movl %edx,used_scale(%rip)
    lock incl applied(%rip)
    leaq room_scale(%rip),%rax
    testq %rax,%rax
    retq
unchanged:
    movq %rsi,%rax
    testq %rsi,%rsi
    retq
time_limit:
    movq %rsi,%rax
    retq

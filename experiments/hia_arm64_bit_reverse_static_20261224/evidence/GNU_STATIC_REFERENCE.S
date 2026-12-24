.text
.global bit_reverse_8_1
.type bit_reverse_8_1, %function
bit_reverse_8_1:
rbit w0,w0
lsr w0,w0,#24
ret
.size bit_reverse_8_1, .-bit_reverse_8_1
.global bit_reverse_8_2
.type bit_reverse_8_2, %function
bit_reverse_8_2:
rbit w0,w0
lsr w0,w0,#24
ret
.size bit_reverse_8_2, .-bit_reverse_8_2
.global bit_reverse_16_1
.type bit_reverse_16_1, %function
bit_reverse_16_1:
rbit w0,w0
lsr w0,w0,#16
ret
.size bit_reverse_16_1, .-bit_reverse_16_1
.global bit_reverse_16_2
.type bit_reverse_16_2, %function
bit_reverse_16_2:
rbit w0,w0
lsr w0,w0,#16
ret
.size bit_reverse_16_2, .-bit_reverse_16_2
.global bit_reverse_32_1
.type bit_reverse_32_1, %function
bit_reverse_32_1:
rbit w0,w0
ret
.size bit_reverse_32_1, .-bit_reverse_32_1
.global bit_reverse_32_2
.type bit_reverse_32_2, %function
bit_reverse_32_2:
rbit w0,w0
ret
.size bit_reverse_32_2, .-bit_reverse_32_2
.global bit_reverse_64_1
.type bit_reverse_64_1, %function
bit_reverse_64_1:
rbit x0,x0
ret
.size bit_reverse_64_1, .-bit_reverse_64_1
.global bit_reverse_64_2
.type bit_reverse_64_2, %function
bit_reverse_64_2:
rbit x0,x0
ret
.size bit_reverse_64_2, .-bit_reverse_64_2

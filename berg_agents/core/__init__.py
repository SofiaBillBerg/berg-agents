
#

B
e
r
g

A
g
e
n
t
s

i
s

a

s
o
p
h
i
s
t
i
c
a
t
e
d

m
u
l
t
i
-
a
g
e
n
t

s
y
s
t
e
m

b
u
i
l
t

w
i
t
h

a

m
o
d
u
l
a
r
,

e
x
t
e
n
s
i
b
l
e

a
r
c
h
i
t
e
c
t
u
r
e
.

#

T
h
e

s
y
s
t
e
m

f
o
l
l
o
w
s

a

h
a
r
n
e
s
s
-
b
a
s
e
d

e
x
e
c
u
t
i
o
n

m
o
d
e
l

w
i
t
h

m
u
l
t
i
p
l
e

s
p
e
c
i
a
l
i
z
e
d

a
g
e
n
t
s

w
o
r
k
i
n
g

t
o
g
e
t
h
e
r
.

#

#

C
o
p
y
r
i
g
h
t

(
C
)

2
0
2
6

S
o
f
i
a

B
i
l
l
g
e
r

B
e
r
g
s
t
r
ö
m

<
s
o
f
i
a
.
b
i
l
l
g
e
r
.
b
e
r
g
s
t
r
o
m
@
g
m
a
i
l
.
c
o
m
>

#

#

T
h
i
s

p
r
o
g
r
a
m

i
s

f
r
e
e

s
o
f
t
w
a
r
e
:

y
o
u

c
a
n

r
e
d
i
s
t
r
i
b
u
t
e

i
t

a
n
d
/
o
r

m
o
d
i
f
y

#

i
t

u
n
d
e
r

t
h
e

t
e
r
m
s

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

a
s

#

p
u
b
l
i
s
h
e
d

b
y

t
h
e

F
r
e
e

S
o
f
t
w
a
r
e

F
o
u
n
d
a
t
i
o
n
,

e
i
t
h
e
r

v
e
r
s
i
o
n

3

o
f

t
h
e

#

L
i
c
e
n
s
e
,

o
r

(
a
t

y
o
u
r

o
p
t
i
o
n
)

a
n
y

l
a
t
e
r

v
e
r
s
i
o
n
.

#

#

T
h
i
s

p
r
o
g
r
a
m

i
s

d
i
s
t
r
i
b
u
t
e
d

i
n

t
h
e

h
o
p
e

t
h
a
t

i
t

w
i
l
l

b
e

u
s
e
f
u
l
,

#

b
u
t

W
I
T
H
O
U
T

A
N
Y

W
A
R
R
A
N
T
Y
;

w
i
t
h
o
u
t

e
v
e
n

t
h
e

i
m
p
l
i
e
d

w
a
r
r
a
n
t
y

o
f

#

M
E
R
C
H
A
N
T
A
B
I
L
I
T
Y

o
r

F
I
T
N
E
S
S

F
O
R

A

P
A
R
T
I
C
U
L
A
R

P
U
R
P
O
S
E
.

S
e
e

t
h
e

#

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

f
o
r

m
o
r
e

d
e
t
a
i
l
s
.

#

#

Y
o
u

s
h
o
u
l
d

h
a
v
e

r
e
c
e
i
v
e
d

a

c
o
p
y

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

#

a
l
o
n
g

w
i
t
h

t
h
i
s

p
r
o
g
r
a
m
.

I
f

n
o
t
,

s
e
e

<
h
t
t
p
s
:
/
/
g
n
u
.
o
r
g
/
l
i
c
e
n
s
e
s
/
a
g
p
l
-
3
.
0
.
h
t
m
l
>
.

"
"
"
C
o
r
e

a
g
e
n
t

i
n
t
e
r
f
a
c
e
s

a
n
d

h
a
r
n
e
s
s

c
o
m
p
o
n
e
n
t
s
.
"
"
"

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
c
o
r
e
.
h
a
r
n
e
s
s

i
m
p
o
r
t

H
a
r
n
e
s
s

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
c
o
r
e
.
i
n
t
e
r
f
a
c
e

i
m
p
o
r
t

(

A
b
s
t
r
a
c
t
A
g
e
n
t
,

A
g
e
n
t
R
e
s
u
l
t
,

R
i
s
k
L
e
v
e
l
,

T
a
s
k
C
o
m
p
l
e
x
i
t
y
,

T
a
s
k
C
o
n
t
e
x
t
,

)

_
_
a
l
l
_
_

=

[

"
A
b
s
t
r
a
c
t
A
g
e
n
t
"
,

"
A
g
e
n
t
R
e
s
u
l
t
"
,

"
H
a
r
n
e
s
s
"
,

"
R
i
s
k
L
e
v
e
l
"
,

"
T
a
s
k
C
o
m
p
l
e
x
i
t
y
"
,

"
T
a
s
k
C
o
n
t
e
x
t
"
,

]


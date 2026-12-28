    struct blob user = ask(n);
    if (cmd.tool != 254) return user;
    n = frame(5, 0, 0);
    append(&n, user.p, user.n);
    drop(user);
    return seal(wire, n);

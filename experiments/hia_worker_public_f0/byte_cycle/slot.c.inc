    bootstrap(argv[4], argv[2], argv[3], argv[5]);
    check(assets[254].role == EXE, "guardian approval role");
    files[254] = seal(guardian.p, guardian.n);
    identify(files[254], 254, NULL);
    ready[254] = 1;

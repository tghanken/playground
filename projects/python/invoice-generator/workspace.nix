{...}: {
  perSystem = {pkgs, ...}: let
    invoice-generator = pkgs.writeShellApplication {
      name = "invoice-generator";
      runtimeInputs = [pkgs.uv];
      text = ''
        export PYTHONPATH=${./.}
        uv run ${./invoice.py} "$@"
      '';
    };
  in {
    packages = {
      inherit invoice-generator;
    };
    apps = {
      invoice-generator.program = invoice-generator;
    };
    checks = {
      invoice-tests =
        pkgs.runCommand "invoice-tests" {
          nativeBuildInputs = [(pkgs.python3.withPackages (p: [p.fpdf2 p.pytest p.dateutil]))];
        } ''
          export PYTHONPATH=${./.}
          pytest ${./tests}
          touch $out
        '';
    };
  };
}

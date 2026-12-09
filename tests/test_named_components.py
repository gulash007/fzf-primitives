from fzf_primitives.actions import ShellCommand
from fzf_primitives.core.FzfPrompt.action_menu.binding import Binding
from fzf_primitives.core.FzfPrompt.action_menu.parametrized_actions import ParametrizedAction
from fzf_primitives.core.FzfPrompt.action_menu.transform import Transform
from fzf_primitives.core.FzfPrompt.previewer.actions import ChangePreviewLabel, ChangePreviewWindow
from fzf_primitives.core.FzfPrompt.server import PromptEndingAction, ServerCall


def get_names_when_using_lambdas():
    binding = Binding(
        None,
        ShellCommand("echo hello", "execute-silent"),
        ServerCall(lambda pd: "output"),
        Transform(lambda pd: [ParametrizedAction("echo hello", "become")]),
        ChangePreviewWindow(),
        ChangePreviewLabel("preview"),
        PromptEndingAction("accept", lambda pd: None),
    )
    print("----- test_names_when_using_lambdas -----")
    print("binding.name:", binding.name)
    print("str(binding):", binding)


def get_names_when_using_named_functions():
    def get_output(prompt_data):
        return "output"

    def get_become_echo_hello(prompt_data):
        return [ParametrizedAction("echo hello", "become")]

    def post_processor_that_does_nothing(prompt_data):
        pass

    binding = Binding(
        None,
        ShellCommand("echo hello", "execute-silent"),
        ServerCall(get_output),
        Transform(get_become_echo_hello),
        ChangePreviewWindow(),
        ChangePreviewLabel("preview"),
        PromptEndingAction("accept", post_processor_that_does_nothing),
    )
    print("----- test_names_when_using_named_functions -----")
    print("binding.name:", binding.name)
    print("str(binding):", binding)


def get_names_when_assigning_custom_names():
    binding = Binding(
        "Some binding",
        ShellCommand("echo hello", "execute-silent"),
        ServerCall(lambda pd: "output", "Getting server call output"),
        Transform(lambda pd: [ParametrizedAction("echo hello", "become")], "Become echo hello"),
        ChangePreviewWindow(),
        ChangePreviewLabel("preview"),
        PromptEndingAction("accept"),
    )
    print("----- test_names_when_assigning_custom_names -----")
    print("binding.name:", binding.name)
    print("str(binding):", binding)


if __name__ == "__main__":
    get_names_when_using_lambdas()
    get_names_when_using_named_functions()
    get_names_when_assigning_custom_names()

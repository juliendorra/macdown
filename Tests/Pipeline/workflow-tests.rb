require 'yaml'

workflow = YAML.load_file('.github/workflows/ci.yml')
events = workflow['on'] || workflow[true] # Psych's YAML 1.1 parser treats "on" as true.
%w[push pull_request].each do |event|
  paths = events.fetch(event).fetch('paths')
  abort 'Security and ignore changes must trigger cheap checks' unless ['.gitignore', '.gitleaks*'].all? { |path| paths.include?(path) }
end
jobs = workflow.fetch('jobs')
native = jobs.fetch('macos')
condition = native.fetch('if').gsub(/\s/, '')
expected = "${{ github.event_name == 'workflow_dispatch' && inputs.apple_build }}".gsub(/\s/, '')
abort 'Mac job must require explicit workflow dispatch and apple_build' unless condition == expected
abort 'Mac job must depend on cheap checks' unless native.fetch('needs') == 'portable'
abort 'Mac job must have a bounded timeout' unless native.fetch('timeout-minutes') <= 20
commands = native.fetch('steps').map { |step| step['run'] }.compact
abort 'Mac pipeline must run once, reusing the portable prerequisite' unless commands == [
  'caffeinate -d -i -u python3 Scripts/test_pipeline.py full --portable-checked'
]
checkout = jobs.fetch('portable').fetch('steps').find { |step| step['uses']&.start_with?('actions/checkout@') }
abort 'History scan needs full history and submodules' unless checkout.fetch('with') == {
  'fetch-depth' => 0, 'submodules' => 'recursive'
}
puts 'Workflow economy and test-prerequisite checks passed.'

release = YAML.load_file('.github/workflows/release-macos.yml')
release_events = release['on'] || release[true]
abort 'Release must be manual' unless release_events.keys == ['workflow_dispatch']
abort 'Release must not be cancelled mid-signing/notarization' if release.fetch('concurrency').fetch('cancel-in-progress')
release_jobs = release.fetch('jobs')
abort 'Signing must wait for Linux credential and rights checks' unless release_jobs.fetch('build').fetch('needs') == 'prepare'
abort 'Apple queue wait must run on Linux' unless release_jobs.fetch('wait').fetch('runs-on') == 'ubuntu-latest'
abort 'Stapling requires accepted notarization' unless release_jobs.fetch('staple').fetch('needs') == 'wait'
abort 'Publishing requires successful stapling' unless release_jobs.fetch('publish').fetch('needs') == 'staple'
abort 'Credential preflight must not use a paid Mac' unless release_jobs.fetch('prepare').fetch('runs-on') == 'ubuntu-latest'
puts 'Notarized release economy and stage-order checks passed.'
